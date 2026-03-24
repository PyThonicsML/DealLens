export default function PrintLayout({ children }: { children: React.ReactNode }) {
    return (
        <div style={{ background: '#ffffff', minHeight: '100vh' }}>
            {children}
        </div>
    )
}
