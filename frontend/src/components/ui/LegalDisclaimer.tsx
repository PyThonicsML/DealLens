export function LegalDisclaimer() {
    return (
        <div className="flex flex-col items-center" style={{ paddingTop: 24, paddingBottom: 40 }}>
            <div className="w-full max-w-[600px]">
                <div className="h-px mb-5" style={{ background: '#E8E0C8' }} />
                <p
                    className="text-center font-body leading-relaxed"
                    style={{ fontSize: 12, color: '#A09888', maxWidth: 600 }}
                >
                    DealLens is a calculation tool, not a financial advisor. All outputs are mathematical results derived from user-provided assumptions and do not constitute investment advice, recommendations, or opinions. Users are solely responsible for their inputs and any decisions made. Consult qualified professionals before making financial decisions.
                </p>
            </div>
        </div>
    )
}
