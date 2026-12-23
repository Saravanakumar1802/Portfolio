import { useEffect } from 'react'
import { studio } from '../lib/store'

// Lets the 3D world rest while a dialog covers the page.
export function useCoveredBy(open) {
  useEffect(() => {
    if (!open) return undefined
    studio.set({ covered: true })
    return () => studio.set({ covered: false })
  }, [open])
}
