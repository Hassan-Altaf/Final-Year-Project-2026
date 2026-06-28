import { ImagePlus } from 'lucide-react'
import { useRef, useState } from 'react'

import { Button } from '@/design-system/primitives'

interface Props {
  onUpload: (file: File) => void
  onSkip: () => void
  uploading?: boolean
}

const ALLOWED = ['image/jpeg', 'image/png']
const MAX_BYTES = 5 * 1024 * 1024

export function PhotoUpload({ onUpload, onSkip, uploading }: Props) {
  const inputRef = useRef<HTMLInputElement>(null)
  const [file, setFile] = useState<File | null>(null)
  const [preview, setPreview] = useState<string | null>(null)
  const [error, setError] = useState<string | null>(null)

  const pick = (f: File | undefined) => {
    setError(null)
    if (!f) return
    if (!ALLOWED.includes(f.type)) {
      setError('Only JPEG or PNG images are accepted.')
      return
    }
    if (f.size > MAX_BYTES) {
      setError('Photo must be 5 MB or smaller.')
      return
    }
    setFile(f)
    setPreview(URL.createObjectURL(f))
  }

  return (
    <div className="space-y-3 rounded-xl border border-border p-3">
      <div
        role="button"
        tabIndex={0}
        onClick={() => inputRef.current?.click()}
        onKeyDown={(e) => (e.key === 'Enter' || e.key === ' ') && inputRef.current?.click()}
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault()
          pick(e.dataTransfer.files?.[0])
        }}
        className="flex cursor-pointer flex-col items-center justify-center rounded-lg border-2 border-dashed border-border px-4 py-6 text-center hover:border-primary/50 focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
      >
        {preview ? (
          <img src={preview} alt="Selected evidence" className="max-h-44 rounded-lg object-contain" />
        ) : (
          <>
            <ImagePlus className="mb-2 h-7 w-7 text-muted-foreground" />
            <p className="text-sm font-medium">Tap to add a photo</p>
            <p className="mt-0.5 text-xs text-muted-foreground">JPEG or PNG, up to 5 MB</p>
          </>
        )}
        <input
          ref={inputRef}
          type="file"
          accept="image/jpeg,image/png"
          className="hidden"
          onChange={(e) => pick(e.target.files?.[0] ?? undefined)}
        />
      </div>
      {error && <p className="text-sm text-danger">{error}</p>}
      <div className="flex gap-2">
        <Button fullWidth disabled={!file} loading={uploading} onClick={() => file && onUpload(file)}>
          Attach photo
        </Button>
        <Button variant="outline" onClick={onSkip} disabled={uploading}>
          Skip
        </Button>
      </div>
    </div>
  )
}
