import { create } from 'zustand'
import { persist } from 'zustand/middleware'

interface SavedComplaint {
  id: string
  savedAt: string
}

interface ComplaintsStore {
  saved: SavedComplaint[]
  add: (id: string) => void
  remove: (id: string) => void
}

export const useComplaintsStore = create<ComplaintsStore>()(
  persist(
    (set, get) => ({
      saved: [],
      add: (id) => {
        const trimmed = id.trim().toUpperCase()
        if (!trimmed || get().saved.some((s) => s.id === trimmed)) return
        set({ saved: [{ id: trimmed, savedAt: new Date().toISOString() }, ...get().saved] })
      },
      remove: (id) => set({ saved: get().saved.filter((s) => s.id !== id) }),
    }),
    { name: 'cs-my-complaints' },
  ),
)
