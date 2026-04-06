'use client'

import Link from 'next/link'
import { ArrowLeft } from 'lucide-react'

export default function PrivacyPolicyPage() {
    return (
        <div className="max-w-3xl mx-auto">
            <Link
                href="/dashboard"
                className="inline-flex items-center gap-2 text-sm font-body mb-8 transition-colors duration-150"
                style={{ color: '#8A8A8A' }}
                onMouseEnter={(e) => { ;(e.currentTarget as HTMLElement).style.color = '#c8a960' }}
                onMouseLeave={(e) => { ;(e.currentTarget as HTMLElement).style.color = '#8A8A8A' }}
            >
                <ArrowLeft size={16} />
                Back to Dashboard
            </Link>

            <div
                className="rounded-2xl p-10 md:p-14"
                style={{
                    background: '#FFFFFF',
                    border: '1px solid #E5E2DC',
                    boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                }}
            >
                <h1
                    className="font-display text-3xl md:text-4xl mb-2"
                    style={{ color: '#1A1A1A' }}
                >
                    Privacy Policy
                </h1>
                <p className="text-sm font-body mb-10" style={{ color: '#8A8A8A' }}>
                    Last updated: April 6, 2026
                </p>

                <div className="flex flex-col gap-8 font-body text-[15px] leading-relaxed" style={{ color: '#3A3A3A' }}>
                    <Section title="1. Information We Collect">
                        <div className="flex flex-col gap-4">
                            <div>
                                <strong style={{ color: '#1A1A1A' }}>Account Information:</strong>{' '}
                                Email address and authentication credentials when you create an account.
                            </div>
                            <div>
                                <strong style={{ color: '#1A1A1A' }}>Deal Data:</strong>{' '}
                                Property details, financial assumptions, rent rolls, and other inputs you provide
                                when creating deals. This data is stored to provide the Service.
                            </div>
                            <div>
                                <strong style={{ color: '#1A1A1A' }}>Usage Data:</strong>{' '}
                                We collect basic usage information such as calculation requests and feature usage
                                to maintain and improve the Service.
                            </div>
                        </div>
                    </Section>

                    <Section title="2. How We Use Your Information">
                        <ul className="list-disc pl-5 flex flex-col gap-2">
                            <li>To provide and operate the Service.</li>
                            <li>To authenticate your identity and secure your account.</li>
                            <li>To improve the Service based on usage patterns.</li>
                            <li>We do not sell your data to third parties.</li>
                        </ul>
                    </Section>

                    <Section title="3. AI Processing">
                        Certain features (such as document extraction) may process your uploaded documents
                        through Anthropic&apos;s Claude via OpenRouter. Documents are sent only for the purpose of
                        extracting structured data and are not stored by these third-party providers beyond the
                        processing request.
                    </Section>

                    <Section title="4. Data Storage & Security">
                        <ul className="list-disc pl-5 flex flex-col gap-2">
                            <li>Your data is stored in Supabase (hosted PostgreSQL) with row-level security
                                ensuring only you can access your deals.</li>
                            <li>All connections are encrypted via TLS/HTTPS.</li>
                            <li>We use industry-standard security practices to protect your data.</li>
                        </ul>
                    </Section>

                    <Section title="5. Data Retention">
                        <ul className="list-disc pl-5 flex flex-col gap-2">
                            <li>Your deal data is retained as long as your account is active.</li>
                            <li>Deleted deals are soft-deleted (marked inactive) to maintain audit integrity.
                                They are not accessible to you or other users after deletion.</li>
                            <li>You may request full data deletion by contacting us.</li>
                        </ul>
                    </Section>

                    <Section title="6. Third-Party Services">
                        <p className="mb-3">We use the following third-party services:</p>
                        <ul className="list-disc pl-5 flex flex-col gap-2">
                            <li><strong style={{ color: '#1A1A1A' }}>Supabase</strong> — Authentication and database hosting</li>
                            <li><strong style={{ color: '#1A1A1A' }}>Vercel</strong> — Frontend hosting</li>
                            <li><strong style={{ color: '#1A1A1A' }}>Railway</strong> — Backend hosting</li>
                            <li><strong style={{ color: '#1A1A1A' }}>OpenRouter</strong> — AI document processing (when used)</li>
                            <li><strong style={{ color: '#1A1A1A' }}>FRED API</strong> — Public market rate data</li>
                        </ul>
                    </Section>

                    <Section title="7. Cookies">
                        We use essential cookies for authentication session management.
                        We do not use advertising or tracking cookies.
                    </Section>

                    <Section title="8. Your Rights">
                        <p className="mb-3">You have the right to:</p>
                        <ul className="list-disc pl-5 flex flex-col gap-2">
                            <li>Access your personal data.</li>
                            <li>Request correction of inaccurate data.</li>
                            <li>Request deletion of your data.</li>
                            <li>Export your deal data.</li>
                        </ul>
                    </Section>

                    <Section title="9. Children's Privacy">
                        The Service is not intended for users under 18.
                        We do not knowingly collect data from minors.
                    </Section>

                    <Section title="10. Changes to This Policy">
                        We may update this Privacy Policy at any time.
                        We will notify registered users of material changes via email.
                    </Section>

                    <Section title="11. Contact">
                        Privacy questions? Contact us at{' '}
                        <a href="mailto:legal@deallens.app" className="underline" style={{ color: '#c8a960' }}>
                            legal@deallens.app
                        </a>.
                    </Section>
                </div>
            </div>
        </div>
    )
}

function Section({ title, children }: { title: string; children: React.ReactNode }) {
    return (
        <div>
            <h2 className="font-display text-lg mb-3" style={{ color: '#1A1A1A' }}>{title}</h2>
            <div>{children}</div>
        </div>
    )
}
