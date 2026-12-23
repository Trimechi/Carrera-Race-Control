import { act, fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { api } from '../lib/api'
import { cancelPin, usePin } from '../lib/pin'
import { useStore } from '../lib/store'
import { PinButton, PinDialog, PinGate } from './Pin'

const json = (status: number, body: unknown) => new Response(JSON.stringify(body), { status })

/** Backend with PIN 0815: protected requests answer 401 until it was entered. */
function fakeBackend() {
  let unlocked = false
  const status = () => ({ enabled: true, unlocked, locks_in_s: unlocked ? 600 : 0 })
  return vi.fn(async (url: string, init?: RequestInit) => {
    if (url === '/api/pin/unlock') {
      if ((JSON.parse(String(init?.body)) as { pin: string }).pin !== '0815') {
        return json(403, { detail: 'Wrong PIN', code: 'pin_wrong' })
      }
      unlocked = true
      return json(200, status())
    }
    if (url === '/api/pin/lock') {
      unlocked = false
      return json(200, status())
    }
    return unlocked ? json(200, { layouts: [] }) : json(401, { detail: 'PIN', code: 'pin_required' })
  })
}

describe('race director PIN', () => {
  beforeEach(() => {
    vi.stubGlobal('fetch', fakeBackend())
    useStore.setState({ language: 'en' })
    usePin.setState({ enabled: true, unlocked: false, asking: false })
  })
  afterEach(() => {
    if (usePin.getState().asking) act(() => cancelPin())
    vi.unstubAllGlobals()
  })

  it('asks for the PIN when a request needs it, then repeats the request', async () => {
    render(<PinDialog />)
    let result: Promise<unknown> = Promise.resolve()
    act(() => {
      result = api.deleteLayout('x')
    })
    const input = await screen.findByTestId('pin-input')
    fireEvent.change(input, { target: { value: '1111' } })
    fireEvent.click(screen.getByRole('button', { name: 'Unlock' }))
    expect(await screen.findByRole('alert')).toHaveTextContent('Wrong PIN')
    fireEvent.change(input, { target: { value: '0815' } })
    fireEvent.click(screen.getByRole('button', { name: 'Unlock' }))
    await expect(result).resolves.toEqual({ layouts: [] })
    await waitFor(() => expect(screen.queryByTestId('pin-input')).toBeNull())
  })

  it('cancelling rejects the request', async () => {
    render(<PinDialog />)
    const failed = expect(api.deleteLayout('x')).rejects.toMatchObject({ code: 'pin_required' })
    fireEvent.click(await screen.findByRole('button', { name: 'Cancel' }))
    await failed
  })

  it('the gate hides a page, and keeps it open when the session ends', () => {
    render(<PinGate>setup page</PinGate>)
    expect(screen.queryByText('setup page')).toBeNull()
    act(() => usePin.setState({ unlocked: true }))
    expect(screen.getByText('setup page')).toBeInTheDocument()
    act(() => usePin.setState({ unlocked: false }))
    expect(screen.getByText('setup page')).toBeInTheDocument()
  })

  it('the header button is hidden without a PIN and locks when unlocked', async () => {
    usePin.setState({ enabled: false, unlocked: true })
    render(<PinButton />)
    expect(screen.queryByTestId('pin-button')).toBeNull()
    act(() => usePin.setState({ enabled: true, unlocked: true }))
    fireEvent.click(screen.getByTestId('pin-button'))
    await waitFor(() => expect(usePin.getState().unlocked).toBe(false))
  })
})
