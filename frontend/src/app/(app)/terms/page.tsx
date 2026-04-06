'use client'

import Link from 'next/link'
import { ArrowLeft } from 'lucide-react'

export default function TermsOfServicePage() {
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
                    Terms of Service
                </h1>
                <p className="text-sm font-body mb-10" style={{ color: '#8A8A8A' }}>
                    Last updated: April 6, 2026
                </p>

                <div className="flex flex-col gap-8 font-body text-[15px] leading-relaxed" style={{ color: '#3A3A3A' }}>
                    <Section title="1. Acceptance of Terms">
                        By accessing or using DealLens (&quot;the Service&quot;), you agree to be bound by these Terms of Service.
                        If you do not agree, do not use the Service.
                    </Section>

                    <Section title="2. Description of Service">
                        DealLens is a real estate underwriting platform that provides financial modeling tools,
                        including cash flow projections, debt sizing, return calculations, and risk analysis.
                        The Service is provided by DealLens.
                    </Section>

                    <Section title="3. User Accounts">
                        <ul className="list-disc pl-5 flex flex-col gap-2">
                            <li>You must provide accurate information when creating an account.</li>
                            <li>You are responsible for maintaining the security of your login credentials.</li>
                            <li>You must be at least 18 years old to use the Service.</li>
                            <li>One person per account. No shared or automated accounts.</li>
                        </ul>
                    </Section>

                    <Section title="4. Acceptable Use">
                        <p className="mb-2">You agree not to:</p>
                        <ul className="list-disc pl-5 flex flex-col gap-2">
                            <li>Use the Service for any unlawful purpose.</li>
                            <li>Attempt to access other users&apos; data or accounts.</li>
                            <li>Reverse-engineer, decompile, or attempt to extract the source code.</li>
                            <li>Overload the Service with automated requests beyond normal usage.</li>
                        </ul>
                    </Section>

                    <Section title="5. Financial Disclaimer">
                        DealLens provides financial modeling tools for informational and analytical purposes only.
                        The Service does not provide investment advice, legal advice, tax advice, or any professional
                        financial recommendation. All outputs — including IRR projections, cash flow models, debt sizing,
                        viability scores, and risk analysis — are estimates based on user-provided inputs and assumptions.
                        Users are solely responsible for verifying all calculations and making their own investment decisions.
                        DealLens makes no guarantee of accuracy or completeness.
                        DealLens is not a registered investment adviser, broker-dealer, or financial institution.
                    </Section>

                    <Section title="6. Intellectual Property">
                        <ul className="list-disc pl-5 flex flex-col gap-2">
                            <li>Your deal data belongs to you. We do not claim ownership of data you input.</li>
                            <li>The DealLens platform, engine, design, and code are the property of DealLens.</li>
                        </ul>
                    </Section>

                    <Section title="7. Data & Privacy">
                        Your use of the Service is also governed by our{' '}
                        <Link href="/privacy" className="underline" style={{ color: '#c8a960' }}>
                            Privacy Policy
                        </Link>.
                        By using DealLens, you consent to the collection and use of information as described therein.
                    </Section>

                    <Section title="8. Service Availability">
                        We aim to keep DealLens available at all times but do not guarantee uninterrupted service.
                        We may modify, suspend, or discontinue features at any time without prior notice.
                    </Section>

                    <Section title="9. Limitation of Liability">
                        To the maximum extent permitted by law, DealLens shall not be liable for any indirect,
                        incidental, special, or consequential damages arising from your use of the Service, including
                        but not limited to financial losses resulting from reliance on DealLens outputs.
                    </Section>

                    <Section title="10. Termination">
                        We may suspend or terminate your account at our discretion if you violate these terms.
                        You may delete your account at any time.
                    </Section>

                    <Section title="11. Changes to Terms">
                        We may update these Terms at any time. Continued use of the Service after changes constitutes acceptance.
                    </Section>

                    <Section title="12. Contact">
                        Questions about these terms? Contact us at{' '}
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
