import { createClient } from '@/lib/supabase/client'

const API_BASE = process.env.NEXT_PUBLIC_API_URL || 'http://localhost:8000'
const DEV_BYPASS = process.env.NEXT_PUBLIC_DEV_BYPASS_AUTH === 'true'

async function getAuthHeaders(): Promise<Record<string, string>> {
    if (DEV_BYPASS) {
        return { 'Content-Type': 'application/json' }
    }

    const supabase = createClient()
    const { data: { session } } = await supabase.auth.getSession()

    if (!session) {
        if (typeof window !== 'undefined') {
            window.location.href = '/login'
        }
        throw new Error('No active session')
    }

    return {
        'Authorization': `Bearer ${session.access_token}`,
        'Content-Type': 'application/json'
    }
}

async function handleErrorResponse(res: Response): Promise<never> {
    let detail = res.statusText
    try {
        const body = await res.json()
        if (body.detail) detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail)
    } catch {
        // Response body wasn't JSON — fall back to statusText
    }
    throw new Error(`API Error: ${detail}`)
}

export const api = {
    async get(endpoint: string) {
        const headers = await getAuthHeaders()
        const res = await fetch(`${API_BASE}${endpoint}`, { headers })
        if (!res.ok) await handleErrorResponse(res)
        return res.json()
    },

    async post(endpoint: string, body: any) {
        const headers = await getAuthHeaders()
        const res = await fetch(`${API_BASE}${endpoint}`, {
            method: 'POST',
            headers,
            body: JSON.stringify(body)
        })
        if (!res.ok) await handleErrorResponse(res)
        return res.json()
    },

    async put(endpoint: string, body: any) {
        const headers = await getAuthHeaders()
        const res = await fetch(`${API_BASE}${endpoint}`, {
            method: 'PUT',
            headers,
            body: JSON.stringify(body)
        })
        if (!res.ok) await handleErrorResponse(res)
        return res.json()
    },

    async uploadFile(endpoint: string, file: File) {
        const headers = await getAuthHeaders()
        delete headers['Content-Type']
        const formData = new FormData()
        formData.append('file', file)
        const res = await fetch(`${API_BASE}${endpoint}`, {
            method: 'POST',
            headers,
            body: formData
        })
        if (!res.ok) await handleErrorResponse(res)
        return res.json()
    },

    async extractOM(file: File, dealType: string) {
        const headers = await getAuthHeaders()
        delete headers['Content-Type']
        const formData = new FormData()
        formData.append('file', file)
        formData.append('deal_type', dealType)

        const res = await fetch(`${API_BASE}/api/v1/deals/extract-om`, {
            method: 'POST',
            headers,
            body: formData,
        })

        if (!res.ok) {
            const err = await res.json().catch(() => ({ detail: 'Extraction failed' }))
            throw new Error(err.detail || 'Extraction failed')
        }

        return res.json()
    },

    async patch(endpoint: string, body: any) {
        const headers = await getAuthHeaders()
        const res = await fetch(`${API_BASE}${endpoint}`, {
            method: 'PATCH',
            headers,
            body: JSON.stringify(body)
        })
        if (!res.ok) await handleErrorResponse(res)
        return res.json()
    },

    async delete(endpoint: string) {
        const headers = await getAuthHeaders()
        const res = await fetch(`${API_BASE}${endpoint}`, {
            method: 'DELETE',
            headers
        })
        if (!res.ok) await handleErrorResponse(res)
        return res.status === 204 ? null : res.json()
    },

    async downloadBlob(endpoint: string, filename: string): Promise<void> {
        const headers = await getAuthHeaders()
        delete headers['Content-Type']
        const res = await fetch(`${API_BASE}${endpoint}`, { method: 'POST', headers })
        if (!res.ok) await handleErrorResponse(res)

        const blob = await res.blob()
        const url = URL.createObjectURL(blob)
        const a = document.createElement('a')
        a.href = url
        a.download = filename
        document.body.appendChild(a)
        a.click()
        document.body.removeChild(a)
        URL.revokeObjectURL(url)
    }
}
