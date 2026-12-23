import { useEffect, useId, useState } from 'react'
import { useLanguage, useT } from '../i18n/useT'
import { api } from '../lib/api'
import { apiErrorMessage } from '../lib/errors'
import type { CommentarySettings, LineTest, OpenRouterModel, OpenRouterModels } from '../lib/types'

type Patch = Partial<Pick<CommentarySettings, 'openrouter_model' | 'openrouter_vision_model'>>

/** "0.75 / 4.50 $" per million tokens; null when the price varies. */
export function priceLabel(m: OpenRouterModel, lang: string): string | null {
  if (m.input_usd === null || m.output_usd === null) return null
  const f = (n: number) => n.toLocaleString(lang, { minimumFractionDigits: 2, maximumFractionDigits: 3 })
  return `${f(m.input_usd)} / ${f(m.output_usd)} $`
}

function ModelPicker(props: {
  testId: string
  label: string
  hint: string
  value: string
  fallback: string
  models: OpenRouterModel[]
  /** Live commentary: warn about models that always think first. */
  live?: boolean
  onChange: (id: string) => void
}) {
  const { testId, label, hint, value, fallback, models, live = false, onChange } = props
  const t = useT()
  const lang = useLanguage()
  const listId = useId()
  const id = value || fallback
  const chosen = models.find((m) => m.id === id)
  const price = chosen && priceLabel(chosen, lang)
  return (
    <div className="flex flex-col gap-1">
      <label className="flex flex-col gap-1 text-xs uppercase tracking-widest text-dim">
        {label}
        <input
          className="rounded-md border border-line bg-panel-2 px-3 py-2 text-sm normal-case tracking-normal text-ink"
          data-testid={testId}
          list={listId}
          value={value}
          placeholder={fallback}
          maxLength={120}
          spellCheck={false}
          autoComplete="off"
          onChange={(e) => onChange(e.target.value.trim())}
        />
      </label>
      <datalist id={listId}>
        {models.map((m) => (
          <option key={m.id} value={m.id}>
            {[m.name, priceLabel(m, lang)].filter(Boolean).join(' · ')}
          </option>
        ))}
      </datalist>
      <p className="text-sm text-dim" data-testid={`${testId}-info`}>
        {chosen ? [chosen.name, price && t('openrouter.price', { price })].filter(Boolean).join(' · ') : hint}
      </p>
      {models.length > 0 && id !== '' && !chosen && (
        <p className="text-sm text-amber">⚠ {t('openrouter.unknown_model')}</p>
      )}
      {live && chosen?.always_reasons && <p className="text-sm text-amber">⚠ {t('openrouter.always_reasons')}</p>}
    </div>
  )
}

/** Model choice and test button, shown in Settings while OpenRouter is the AI provider. */
export function OpenRouterSettings(props: {
  commentary: CommentarySettings
  hasKey: boolean
  onChange: (patch: Patch) => void
}) {
  const { commentary, hasKey, onChange } = props
  const t = useT()
  const lang = useLanguage()
  const [catalog, setCatalog] = useState<OpenRouterModels | null>(null)
  const [listError, setListError] = useState<unknown>(null)
  const [testing, setTesting] = useState(false)
  const [result, setResult] = useState<{ model: string; line?: LineTest; error?: unknown } | null>(null)

  useEffect(() => {
    let gone = false
    api.openrouterModels().then(
      (c) => !gone && setCatalog(c),
      (e: unknown) => !gone && setListError(e),
    )
    return () => {
      gone = true
    }
  }, [])

  const model = commentary.openrouter_model
  const test = async () => {
    setTesting(true)
    setResult(null)
    try {
      setResult({ model, line: await api.testOpenrouter(model, commentary.language) })
    } catch (error) {
      setResult({ model, error })
    }
    setTesting(false)
  }
  const seconds = (ms: number) =>
    (ms / 1000).toLocaleString(lang, { minimumFractionDigits: 1, maximumFractionDigits: 1 })
  const models = catalog?.models ?? []
  // A result only speaks for the model it was made with.
  const shown = result?.model === model ? result : null
  const good = shown?.line?.fast_enough && shown.line.short_enough

  return (
    <div className="flex flex-col gap-4 rounded-md border border-line p-3 sm:col-span-2" data-testid="openrouter">
      {!hasKey && <p className="text-amber">⚠ {t('openrouter.no_key')}</p>}
      {listError !== null && <p className="text-sm text-amber">⚠ {apiErrorMessage(listError, t)}</p>}
      <div className="grid gap-4 sm:grid-cols-2">
        <ModelPicker
          live
          testId="openrouter-model"
          label={t('openrouter.model')}
          hint={t('openrouter.model_hint')}
          value={model}
          fallback={catalog?.default_model ?? ''}
          models={models}
          onChange={(id) => onChange({ openrouter_model: id })}
        />
        <ModelPicker
          testId="openrouter-vision-model"
          label={t('openrouter.vision_model')}
          hint={t('openrouter.vision_hint')}
          value={commentary.openrouter_vision_model}
          fallback={catalog?.default_vision_model ?? ''}
          models={models.filter((m) => m.vision)}
          onChange={(id) => onChange({ openrouter_vision_model: id })}
        />
      </div>
      <div className="flex flex-wrap items-center gap-3">
        <button
          type="button"
          className="rounded-md bg-panel-2 px-4 py-2 font-bold disabled:opacity-40"
          disabled={testing || !hasKey}
          onClick={() => void test()}
        >
          {t(testing ? 'openrouter.testing' : 'openrouter.test')}
        </button>
        <span className="text-sm text-dim">{t('openrouter.test_hint')}</span>
      </div>
      {shown && (
        <div
          role="status"
          data-testid="openrouter-result"
          className={`rounded-md border px-3 py-2 ${good ? 'border-line' : 'border-amber'}`}
        >
          {shown.line ? (
            <>
              <p>„{shown.line.text}“</p>
              <p className={`text-sm ${good ? 'text-dim' : 'text-amber'}`}>
                {good ? '✓' : '⚠'}{' '}
                {t(
                  !shown.line.fast_enough
                    ? 'openrouter.too_slow'
                    : shown.line.short_enough
                      ? 'openrouter.ok'
                      : 'openrouter.too_long',
                  { s: seconds(shown.line.ms), limit: seconds(shown.line.limit_ms) },
                )}
              </p>
            </>
          ) : (
            <p className="text-amber">⚠ {apiErrorMessage(shown.error, t)}</p>
          )}
        </div>
      )}
      <p className="text-sm text-dim">{t('openrouter.privacy')}</p>
    </div>
  )
}
