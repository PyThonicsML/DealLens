import { NextResponse, type NextRequest } from 'next/server'
import { updateSession } from '@/lib/supabase/middleware'

export async function middleware(request: NextRequest) {
    // Let the landing page load instantly — no auth check needed
    if (request.nextUrl.pathname === '/') {
        return NextResponse.next()
    }
    return await updateSession(request)
}

export const config = {
    matcher: [
        /*
         * Match all paths except static assets.
         * Root "/" is handled below — skip middleware so the
         * landing page loads instantly without a Supabase call.
         */
        '/((?!_next/static|_next/image|favicon.ico|.*\\.(?:svg|png|jpg|jpeg|gif|webp)$).*)',
    ],
}
