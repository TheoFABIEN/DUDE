export const BASE_URL = "/api"

export async function uploadZip(file, specialistId = null) {
  const formData = new FormData()
  formData.append('file', file)
  if (specialistId) {
    formData.append('specialist_id', specialistId)
  }
  const response = await fetch(`${BASE_URL}/upload`, {
    method: 'POST',
    body: formData
  })

  return response.json()
}

export async function downloadResults(results, format) {
  const response = await fetch(`${BASE_URL}/download`, {
    method: 'POST',
    headers: {
      'Content-Type': 'application/json'
    },
    body: JSON.stringify({
      ...results, 
      format: format
    })
  })

  return await response.blob()
}

export async function getSpecialists() {
  const response = await fetch(`${BASE_URL}/specialists`)
  const data = await response.json()
  return data.specialists
}

export async function loadSpecialist(specialistId) {
  const response = await fetch (
    `${BASE_URL}/specialists/${encodeURIComponent(specialistId)}/load`,
    {method: 'POST'}
  )
  if (!response.ok) {
    throw new Error(`Could not load specialist ${specialistId}`)
  }
  return response.json()
}