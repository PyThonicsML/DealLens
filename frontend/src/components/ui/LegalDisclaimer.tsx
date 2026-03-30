export function LegalDisclaimer() {
    return (
        <div className="flex flex-col items-center" style={{ paddingTop: 24, paddingBottom: 40 }}>
            <div className="w-full max-w-[600px]">
                <div className="h-px mb-5" style={{ background: '#E8E0C8' }} />
                <p
                    className="text-center font-body leading-relaxed"
                    style={{ fontSize: 12, color: '#A09888', maxWidth: 600 }}
                >
                    DealLens is a financial analysis tool and does not provide investment advice. Results are based on user-provided assumptions and should not be the sole basis for investment decisions. Consult qualified professionals before making financial decisions.
                </p>
            </div>
        </div>
    )
}
