import { useState, type CSSProperties, type FormEvent, type ReactNode } from 'react'
import { useT } from '../i18n/useT'
import { apiErrorMessage, guarded } from '../lib/errors'
import { askPin, cancelPin, lockPin, submitPin, usePin } from '../lib/pin'
import { Modal } from './Modal'

// A text field with hidden characters instead of type="password": browsers must not offer to
// store the PIN, or the next child gets it filled in.
const HIDDEN = { WebkitTextSecurity: 'disc' } as CSSProperties

function PinForm() {
  const t = useT()
  const [pin, setPin] = useState('')
  const [error, setError] = useState<string | null>(null)
  const [busy, setBusy] = useState(false)
  const submit = async (e: FormEvent) => {
    e.preventDefault()
    if (!pin || busy) return
    setBusy(true)
    try {
      await submitPin(pin)
    } catch (err) {
      setError(apiErrorMessage(err, t))
      setPin('')
      setBusy(false)
    }
  }
  return (
    <form className="flex flex-col gap-4" onSubmit={(e) => void submit(e)}>
      <h2 className="text-lg font-bold">{t('pin.title')}</h2>
      <p className="text-sm text-dim">{t('pin.hint')}</p>
      <input
        autoFocus
        aria-label={t('pin.title')}
        data-testid="pin-input"
        className="num rounded-md border border-line bg-panel-2 px-3 py-3 text-center text-2xl"
        style={HIDDEN}
        type="text"
        inputMode="numeric"
        autoComplete="off"
        maxLength={12}
        value={pin}
        onChange={(e) => setPin(e.target.value.replace(/\D/g, ''))}
      />
      {error && (
        <p role="alert" className="rounded-md border border-amber px-3 py-2 text-amber">
          ⚠ {error}
        </p>
      )}
      <div className="flex justify-end gap-3">
        <button type="button" className="rounded-md bg-panel-2 px-4 py-2 font-bold" onClick={cancelPin}>
          {t('pin.cancel')}
        </button>
        <button
          type="submit"
          className="rounded-md bg-amber px-4 py-2 font-bold text-black disabled:opacity-40"
          disabled={!pin || busy}
        >
          {t('pin.unlock')}
        </button>
      </div>
    </form>
  )
}

/** The one PIN dialog, opened by `askPin` (header, lock screen, or a refused request). */
export function PinDialog() {
  const t = useT()
  const asking = usePin((s) => s.asking)
  if (!asking) return null
  return (
    <Modal label={t('pin.title')} onClose={cancelPin} width="max-w-sm">
      <PinForm />
    </Modal>
  )
}

/** Header button: shows whether this browser is unlocked and toggles it. Hidden without a PIN. */
export function PinButton() {
  const t = useT()
  const enabled = usePin((s) => s.enabled)
  const unlocked = usePin((s) => s.unlocked)
  if (!enabled) return null
  const lock = async () => {
    await guarded(async () => {
      await lockPin()
      window.location.hash = '#/'
    })
  }
  return (
    <button
      type="button"
      data-testid="pin-button"
      className={`rounded-md border px-3 py-1 text-sm font-bold ${
        unlocked ? 'border-amber bg-amber text-black' : 'border-line bg-panel-2 text-ink'
      }`}
      onClick={() => void (unlocked ? lock() : askPin())}
    >
      <span aria-hidden>{unlocked ? '🔓' : '🔒'}</span> {t(unlocked ? 'pin.lock' : 'pin.locked')}
    </button>
  )
}

/**
 * Shows a lock screen instead of a setup page until the PIN was entered. Once the page is open it
 * stays open when the session ends, so unsaved work is not lost: saving asks for the PIN again.
 */
export function PinGate({ children }: { children: ReactNode }) {
  const t = useT()
  const enabled = usePin((s) => s.enabled)
  const unlocked = usePin((s) => s.unlocked)
  const [passed, setPassed] = useState(false)
  if (unlocked && !passed) setPassed(true)
  if (enabled === null) return <p className="p-6 text-dim">{t('common.loading')}</p>
  if (unlocked || passed) return children
  return (
    <section data-testid="pin-gate" className="mx-auto flex max-w-md flex-col items-center gap-4 p-10 text-center">
      <span aria-hidden className="text-5xl">
        🔒
      </span>
      <h2 className="text-xl font-bold">{t('pin.gate_title')}</h2>
      <p className="text-dim">{t('pin.gate_text')}</p>
      <button
        type="button"
        className="rounded-md bg-amber px-5 py-3 font-bold text-black"
        onClick={() => void askPin()}
      >
        {t('pin.enter')}
      </button>
    </section>
  )
}
