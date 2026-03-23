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
            body: JSON.stringify(body),
        })
        if (!res.ok) await handleErrorResponse(res)
        return res.json()
    },

    async uploadFile(endpoint: string, file: File, fieldName = 'file') {
        const headers = await getAuthHeaders()
        delete headers['Content-Type'] // let browser set multipart boundary
        const form = new FormData()
        form.append(fieldName, file)
        const res = await fetch(`${API_BASE}${endpoint}`, {
            method: 'POST',
            headers,
            body: form,
        })
        if (!res.ok) await handleErrorResponse(res)
        return res.json()
    },

    async getBlob(endpoint: string, method: 'GET' | 'POST' = 'POST'): Promise<Blob> {
        const headers = await getAuthHeaders()
        delete headers['Content-Type']
        const res = await fetch(`${API_BASE}${endpoint}`, { method, headers })
        if (!res.ok) await handleErrorResponse(res)
        return res.blob()
    },

    async delete(endpoint: string) {
        const headers = await getAuthHeaders()
        const res = await fetch(`${API_BASE}${endpoint}`, {
            method: 'DELETE',
            headers
        })
        if (!res.ok) await handleErrorResponse(res)
        return res.status === 204 ? null : res.json()
    }
}
