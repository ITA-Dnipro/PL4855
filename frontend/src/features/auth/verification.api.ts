import {authConfig} from "./auth.config.ts";

export type ResendResult = 'sent' | 'limited' | 'error'
export type VerificationResult = 'verified' | 'invalid' | 'error'

function base () {
    return authConfig.base.trim().replace(/\/+$/, '').replace(/\/api$/, '')
}

export const resendVerificationFetch = async (email: string): Promise<ResendResult> => {
    const resultBase = base()
    try {
        const response = await fetch(`${resultBase}/api/auth/resend-verification/`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({email})
        })
        if (response.status === 429) return 'limited'
        return response.ok ? 'sent' : 'error'
    } catch {
        return 'error'
    }
}

export const verifyEmail = async (token: string): Promise<VerificationResult> => {
    const resultBase = base()
    try {
        const response = await fetch(`${resultBase}/api/auth/verify-email/`, {
            method: 'POST',
            headers: {'Content-Type': 'application/json'},
            body: JSON.stringify({token})
        })
        if (response.status === 400) return 'invalid'
        return response.ok ? 'verified' : 'error'
    } catch {
        return 'error'
    }
}
