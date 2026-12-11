"""
Full linear probing pipeline used for running DUDE specialists.

A specialist is a linear head trained on top of frozen Bioclip2 embeddings
(see improve_bioclip_with_linear_probing.ipynb). The backbone (extractor) is
loaded once and can be shared by several specialists.
"""

import math
from dataclasses import dataclass

import open_clip
import torch
import torch.nn.functional as F
from torch import nn

from bioclip_classification import classify_boxes as classify_boxes_bioclip

MODEL_ID = "hf-hub:imageomics/bioclip-2"
EMBED_BATCH = 64

# Label of the catch-all class used during training. A prediction with this
# label (or None) must be re-routed to vanilla Bioclip2 by the caller.
OUT_OF_SCOPE_LABEL = "Other"


@dataclass
class EmbeddingsExtractor:
    """Frozen Bioclip2 image encoder + its preprocessing transform."""
    model: nn.Module
    preprocess: object
    device: str
    model_id: str


@dataclass
class Specialist:
    """Linear head with the metadata saved at training time."""
    head: nn.Linear
    classes: list
    model_id: str


def load_open_clip_embeddings_extractor(device, model_id=MODEL_ID):
    """
    Loads the Bioclip2 image encoder, frozen, with its preprocessing transform.
    The preprocessing must be the same as the one used during training.
    """
    model, _, preprocess = open_clip.create_model_and_transforms(model_id)
    model = model.to(device).eval()
    for p in model.parameters():
        p.requires_grad = False
    return EmbeddingsExtractor(model, preprocess, device, model_id)


def load_specialist(specialist_path, device):
    """
    Loads a specialist saved by the training notebook.
    The checkpoint holds: state_dict, classes, embed_dim, model_id.
    """
    checkpoint = torch.load(
        specialist_path, map_location=device, weights_only=True
    )
    classes = list(checkpoint["classes"])
    head = nn.Linear(int(checkpoint["embed_dim"]), len(classes)).to(device)
    head.load_state_dict(checkpoint["state_dict"])
    return Specialist(head.eval(), classes, checkpoint["model_id"])


def check_compatibility(extractor, specialist):
    """
    Raises ValueError if the specialist was not trained on the backbone
    used by the extractor.
    """
    if extractor.model_id != specialist.model_id:
        raise ValueError(
            f"Backbone mismatch: extractor is '{extractor.model_id}', "
            f"specialist was trained on '{specialist.model_id}'."
        )


def crop_boxes(img, boxes):
    """
    Extracts bounding boxes as PIL images from the base image, with the same
    rounding and clipping as during training.
    Inputs:
        - img (PIL image): base image.
        - boxes (list): list of N lists with format [x1, y1, x2, y2].
    Returns:
        - list of N PIL images (RGB). An invalid (empty) box gives None, so
          that the output stays aligned with the input boxes.
    """
    img = img.convert("RGB")
    width, height = img.size
    crops = []
    for x1, y1, x2, y2 in boxes:
        x1, y1 = max(0, int(x1)), max(0, int(y1))
        x2, y2 = min(width, math.ceil(x2)), min(height, math.ceil(y2))
        if x2 <= x1 or y2 <= y1:
            crops.append(None)
        else:
            crops.append(img.crop((x1, y1, x2, y2)))
    return crops


@torch.no_grad()
def embed_crops(pil_crops, extractor, batch_size=EMBED_BATCH):
    """
    L2-normalized Bioclip2 embeddings for a list of PIL images.
    Returns a tensor [N, D] on the extractor device.
    """
    use_amp = str(extractor.device).startswith("cuda")
    feats = []
    for i in range(0, len(pil_crops), batch_size):
        batch = pil_crops[i:i + batch_size]
        x = torch.stack([extractor.preprocess(c) for c in batch])
        x = x.to(extractor.device)
        with torch.autocast(
            device_type="cuda" if use_amp else "cpu",
            dtype=torch.float16,
            enabled=use_amp
        ):
            z = extractor.model.encode_image(x)
        # Same normalization as in the training notebook
        feats.append(F.normalize(z.float(), dim=-1))
    return torch.cat(feats)


def predict_boxes_classes(pil_crops, extractor, specialist, top_k=5):
    """
    Linear head classification for each cropped bounding box.
    Inputs:
        - pil_crops (list): cropped boxes in PIL format (None for invalid
          boxes).
        - extractor (EmbeddingsExtractor)
        - specialist (Specialist)
    Returns:
        - list of dict {"pred": str | None, "top_k": [(name, score), ...]},
          same format as the vanilla Bioclip2 classifier. Scores are softmax
          probabilities.
    """
    output = [{"pred": None, "top_k": []} for _ in pil_crops]
    valid_idx = [i for i, c in enumerate(pil_crops) if c is not None]
    if not valid_idx:
        return output

    embeddings = embed_crops([pil_crops[i] for i in valid_idx], extractor)
    if embeddings.shape[1] != specialist.head.in_features:
        raise ValueError(
            f"Embedding dim {embeddings.shape[1]} does not match the head "
            f"input dim {specialist.head.in_features}."
        )

    with torch.no_grad():
        head_device = specialist.head.weight.device
        probs = F.softmax(specialist.head(embeddings.to(head_device)), dim=-1)

    k = min(top_k, len(specialist.classes))
    scores, indices = probs.topk(k, dim=-1)
    for row, i in enumerate(valid_idx):
        topk = [
            (specialist.classes[j], float(s))
            for s, j in zip(scores[row].tolist(), indices[row].tolist())
        ]
        output[i] = {"pred": topk[0][0], "top_k": topk}
    return output


def classify_boxes(img, boxes, extractor, specialist, top_k=5):
    """
    Quality of life function: crops the boxes and classifies them.
    """
    pil_crops = crop_boxes(img, boxes)
    return predict_boxes_classes(pil_crops, extractor, specialist, top_k)


def needs_fallback(result):
    """
    True if a prediction is outside the specialist's scope and must be
    re-routed to vanilla Bioclip2. Used in classify_with_fallback().
    """
    return result["pred"] is None or result["pred"] == OUT_OF_SCOPE_LABEL


def classify_with_fallback(img, boxes, extractor, specialist, classifier):
    """
    Classifies boxes with the specialist, and re-routes the ones that are out
    of its scope to vanilla Bioclip2. Results keep the order of the boxes and
    carry a "source" field ("specialist" or "bioclip2").
    Inputs:
        - img (PIL image): base image.
        - boxes (list): list of N lists with format [x1, y1, x2, y2].
        - extractor (EmbeddingsExtractor)
        - specialist (Specialist)
        - classifier: vanilla Bioclip2 classifier (TreeOfLifeClassifier).
    Returns:
        - list of N dict {"pred", "top_k", "source"}
    """
    results = classify_boxes(img, boxes, extractor, specialist)
    for res in results:
        res["source"] = "specialist"

    fallback_idx = [i for i, res in enumerate(results) if needs_fallback(res)]
    if fallback_idx:
        fallback_results = classify_boxes_bioclip(
            img, [boxes[i] for i in fallback_idx], classifier
        )
        for i, res in zip(fallback_idx, fallback_results):
            res["source"] = "bioclip2"
            results[i] = res
    return results