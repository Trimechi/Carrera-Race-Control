import { useEffect } from 'react'
import { create } from 'zustand'
import { api, setPinPrompter } from './api'
import { useStore } from './store'
import type { PinStatus } from './types'

/**
 * Race director PIN (docs/PROTOCOL.md "Race director PIN"). The server decides what is locked;
 * this only mirrors the state and asks for the PIN when a request answers `pin_required`.
 */
interface PinState {
  /** null = not known yet. */
  enabled: boolean | null
  unlocked: boolean
  /** The PIN dialog is open. */
  asking: boolean
}

export const usePin = create<PinState>(() => ({ enabled: null, unlocked: false, asking: false }))

function apply(s: PinStatus): void {
  usePin.setState({ enabled: s.enabled, unlocked: s.unlocked })
}

export async function refreshPin(): Promise<void> {
  try {
    apply(await api.pinStatus())
  } catch {
    // offline: keep what we have; the next reconnect asks again
  }
}

let pending: Promise<boolean> | null = null
let settle: (ok: boolean) => void = () => undefined

/** Open the PIN dialog; resolves true once unlocked, false when cancelled. */
export function askPin(): Promise<boolean> {
  pending ??= new Promise<boolean>((resolve) => {
    settle = resolve
    usePin.setState({ asking: true })
  })
  return pending
}

function close(ok: boolean): void {
  usePin.setState({ asking: false })
  pending = null
  settle(ok)
}

export const cancelPin = (): void => close(false)

/** Try a PIN; rejects with the ApiError (`pin_wrong`, `pin_locked_out`) and keeps the dialog open. */
export async function submitPin(pin: string): Promise<void> {
  apply(await api.unlockPin(pin))
  close(true)
}

export async function lockPin(): Promise<void> {
  apply(await api.lockPin())
}

setPinPrompter(() => {
  usePin.setState({ enabled: true, unlocked: false })
  return askPin()
})

const POLL_MS = 30_000

/** Keep the lock state fresh: on (re)connect, and while unlocked (the server locks when idle). */
export function usePinSync(): void {
  const ws = useStore((s) => s.ws)
  const poll = usePin((s) => s.enabled === true && s.unlocked)
  useEffect(() => {
    if (ws === 'open') void refreshPin()
  }, [ws])
  useEffect(() => {
    if (!poll) return
    const timer = setInterval(() => void refreshPin(), POLL_MS)
    return () => clearInterval(timer)
  }, [poll])
}
