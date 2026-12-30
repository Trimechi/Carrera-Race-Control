import { fireEvent, render, screen, waitFor } from '@testing-library/react'
import { afterEach, beforeEach, describe, expect, it, vi } from 'vitest'
import { useStore } from '../lib/store'
import { settingsResponse } from '../test/fixtures'
import { OpenRouterSettings } from './OpenRouterSettings'

const CATALOG = {
  models: [
    { id: 'a/fast', name: 'Fast', vision: false, always_reasons: false, input_usd: 0.1, output_usd: 0.4 },
    { id: 'b/eyes', name: 'Eyes', vision: true, always_reasons: true, input_usd: null, output_usd: null },
  ],
  default_model: 'a/fast',
  default_vision_model: 'b/eyes',
}

function setup(model: string, answer: { status: number; body: unknown }, hasKey = true) {
  const onChange = vi.fn()
  const fetchMock = vi.fn<(url: string, init?: RequestInit) => Promise<Response>>(async (url) =>
    url === '/api/openrouter/models'
      ? new Response(JSON.stringify(CATALOG))
      : new Response(JSON.stringify(answer.body), { status: answer.status }),
  )
  vi.stubGlobal('fetch', fetchMock)
  const commentary = { ...settingsResponse().commentary, openrouter_model: model }
  render(<OpenRouterSettings commentary={commentary} hasKey={hasKey} onChange={onChange} />)
  return { onChange, fetchMock }
}

const line = (ms: number) => ({ text: 'Go Blitz!', ms, limit_ms: 2500, fast_enough: ms <= 2500, short_enough: true })

describe('OpenRouterSettings', () => {
  beforeEach(() => useStore.setState({ language: 'en' }))
  afterEach(() => vi.unstubAllGlobals())

  it('shows the default model with its price and offers only image models for the photo', async () => {
    const { onChange } = setup('', { status: 200, body: line(800) })
    await waitFor(() => expect(screen.getByTestId('openrouter-model-info')).toHaveTextContent('Fast'))
    expect(screen.getByTestId('openrouter-model-info')).toHaveTextContent('0.10 / 0.40 $')
    const vision = screen.getByTestId('openrouter-vision-model') as HTMLInputElement
    expect([...vision.list!.options].map((o) => o.value)).toEqual(['b/eyes'])
    fireEvent.change(screen.getByTestId('openrouter-model'), { target: { value: 'b/eyes' } })
    expect(onChange).toHaveBeenCalledWith({ openrouter_model: 'b/eyes' })
  })

  it('tests the model that is entered and says when it is too slow', async () => {
    const { fetchMock } = setup('b/eyes', { status: 200, body: line(4100) })
    expect(await screen.findByText(/thinks before every answer/)).toBeInTheDocument()
    fireEvent.click(screen.getByRole('button', { name: 'Test' }))
    const result = await screen.findByTestId('openrouter-result')
    expect(result).toHaveTextContent('Go Blitz!')
    expect(result).toHaveTextContent('4.1')
    expect(result).toHaveTextContent('Too slow')
    const call = fetchMock.mock.calls.find(([url]) => url === '/api/openrouter/test')
    expect(JSON.parse(String(call?.[1]?.body))).toEqual({ model: 'b/eyes', language: 'en' })
  })

  it('translates a failed test, and needs a key', async () => {
    setup('a/fast', { status: 503, body: { detail: 'x', code: 'llm_no_credit' } })
    fireEvent.click(screen.getByRole('button', { name: 'Test' }))
    expect(await screen.findByTestId('openrouter-result')).toHaveTextContent('credit')
  })

  it('cannot test without a key', async () => {
    setup('gone/model', { status: 200, body: line(1) }, false)
    expect(screen.getByRole('button', { name: 'Test' })).toBeDisabled()
    expect(await screen.findByText(/not in the list/)).toBeInTheDocument()
  })
})
