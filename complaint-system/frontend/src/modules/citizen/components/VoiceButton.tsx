import { Mic, Square } from 'lucide-react'
import { useRef, useState } from 'react'

import { Button } from '@/design-system/primitives'
import { transcribe } from '@/shared/api/conversation'

interface Props {
  onTranscript: (text: string) => void
  disabled?: boolean
}

/** Records audio (MediaRecorder) and transcribes it via the voice endpoint.
 *  Renders nothing if the browser lacks recording support. */
export function VoiceButton({ onTranscript, disabled }: Props) {
  const supported =
    typeof navigator !== 'undefined' &&
    !!navigator.mediaDevices?.getUserMedia &&
    typeof MediaRecorder !== 'undefined'

  const [recording, setRecording] = useState(false)
  const [busy, setBusy] = useState(false)
  const recorderRef = useRef<MediaRecorder | null>(null)
  const chunksRef = useRef<Blob[]>([])

  if (!supported) return null

  const start = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ audio: true })
      const recorder = new MediaRecorder(stream)
      chunksRef.current = []
      recorder.ondataavailable = (e) => e.data.size && chunksRef.current.push(e.data)
      recorder.onstop = async () => {
        stream.getTracks().forEach((t) => t.stop())
        setBusy(true)
        try {
          const result = await transcribe(new Blob(chunksRef.current, { type: 'audio/webm' }))
          if (result.text) onTranscript(result.text)
        } catch {
          // Voice disabled / failed — the citizen can still type.
        } finally {
          setBusy(false)
        }
      }
      recorder.start()
      recorderRef.current = recorder
      setRecording(true)
    } catch {
      setRecording(false)
    }
  }

  const stop = () => {
    recorderRef.current?.stop()
    setRecording(false)
  }

  return (
    <Button
      type="button"
      size="icon"
      variant={recording ? 'danger' : 'outline'}
      loading={busy}
      disabled={disabled}
      onClick={recording ? stop : start}
      aria-label={recording ? 'Stop recording' : 'Record voice message'}
      title={recording ? 'Stop' : 'Speak'}
    >
      {recording ? <Square className="h-5 w-5" /> : <Mic className="h-5 w-5" />}
    </Button>
  )
}
