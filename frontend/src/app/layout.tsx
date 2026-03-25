import type { Metadata } from 'next'
import { DM_Serif_Display, DM_Sans, JetBrains_Mono } from 'next/font/google'
import './globals.css'
import { Providers } from '@/components/providers/query-provider'
import { Toaster } from 'sonner'

const dmSerif = DM_Serif_Display({
  weight: '400',
  subsets: ['latin'],
  variable: '--font-display',
})

const dmSans = DM_Sans({
  weight: ['400', '500', '700'],
  subsets: ['latin'],
  variable: '--font-body',
})

const jetbrainsMono = JetBrains_Mono({
  weight: ['400', '500'],
  subsets: ['latin'],
  variable: '--font-mono',
})

export const metadata: Metadata = {
  title: 'DealLens — Real Estate Underwriting',
  description: 'Real Estate Underwriting Platform',
}

export default function RootLayout({
  children,
}: Readonly<{
  children: React.ReactNode
}>) {
  return (
    <html lang="en" className={`${dmSerif.variable} ${dmSans.variable} ${jetbrainsMono.variable}`}>
      <body className="antialiased font-body" style={{ background: '#F4F2ED', color: '#1A1A1A' }}>
        <Providers>
          {children}
          <Toaster
            theme="light"
            toastOptions={{
              style: {
                background: '#FFFFFF',
                border: '1px solid #E5E2DC',
                color: '#1A1A1A',
                boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
              },
            }}
          />
        </Providers>
      </body>
    </html>
  )
}
