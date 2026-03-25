'use client'

import { use } from 'react'
import { useQuery } from '@tanstack/react-query'
import { motion } from 'framer-motion'
import { Loader2, AlertCircle } from 'lucide-react'
import { api } from '@/lib/api'
import { GOLD } from '@/lib/motion'
import { NewDealForm } from '../../new/form/page'
import RefinanceForm from '../../new/form/refinance-form'
import AcquisitionForm from '../../new/form/acquisition-form'
import {
    mapProformaToGroundUpForm,
    mapRefinancePayloadToForm,
    mapAcquisitionPayloadToForm,
} from '@/lib/utils/reverseMapper'

export default function EditDealPage({ params }: { params: Promise<{ dealId: string }> }) {
    const unwrappedParams = use(params)
    const dealId = unwrappedParams.dealId

    const { data: deal, isLoading, isError } = useQuery({
        queryKey: ['deal', dealId],
        queryFn: () => api.get(`/api/v1/deals/${dealId}`),
    })

    if (isLoading) {
        return (
            <div className="flex items-center justify-center min-h-[60vh]">
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    className="flex flex-col items-center gap-4"
                >
                    <Loader2
                        size={32}
                        className="animate-spin"
                        style={{ color: '#c8a960' }}
                    />
                    <p className="font-body text-sm" style={{ color: '#6B6B6B' }}>
                        Loading deal data...
                    </p>
                </motion.div>
            </div>
        )
    }

    if (isError || !deal) {
        return (
            <div className="flex items-center justify-center min-h-[60vh]">
                <motion.div
                    initial={{ opacity: 0 }}
                    animate={{ opacity: 1 }}
                    className="flex flex-col items-center gap-4 p-8 rounded-2xl border"
                    style={{
                        background: '#FFFFFF',
                        borderColor: 'rgba(198,40,40,0.2)',
                        boxShadow: '0 1px 4px rgba(0,0,0,0.05), 0 4px 16px rgba(0,0,0,0.03)',
                    }}
                >
                    <AlertCircle size={32} style={{ color: '#C62828' }} />
                    <p className="font-body text-sm" style={{ color: '#1A1A1A' }}>
                        Failed to load deal. It may have been deleted.
                    </p>
                </motion.div>
            </div>
        )
    }

    const proforma = deal.proforma_data
    const dealType = proforma?.deal_type || 'ground_up'

    if (dealType === 'refinance') {
        const editData = mapRefinancePayloadToForm(proforma)
        return <RefinanceForm editData={editData} editDealId={dealId} />
    }

    if (dealType === 'acquisition') {
        const editData = mapAcquisitionPayloadToForm(proforma)
        return <AcquisitionForm editData={editData} editDealId={dealId} />
    }

    // ground_up or value_add
    const editData = { ...mapProformaToGroundUpForm(proforma), _dealType: dealType }
    return <NewDealForm editData={editData} editDealId={dealId} />
}
