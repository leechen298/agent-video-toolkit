import { useEffect, useRef, useState } from 'react'
import {
  Check, ChevronDown, Clapperboard, Copy, FolderOpen, Pause, Play, RotateCcw,
} from 'lucide-react'
import { AlpineScene } from './alpineScene.tsx'
import { homeFilms, type HomeFilm } from './firstFilm.ts'
import { creationPrompt, creationTitle } from './start.ts'
import { useIntro } from './useIntro.ts'
import { useShelf } from './ui.tsx'

function Example({ suspended }: { suspended: boolean }) {
  const { t } = useShelf()
  const { time, playing, step, toggle, select } = useIntro(suspended)
  const ended = time === 15
  const control = ended ? t('Replay', '重播', 'もう一度再生')
    : playing ? t('Pause', '暂停', '一時停止') : t('Play', '播放', '再生')
  const labels = [t('Your idea', '说想法', 'アイデア'), t('First shot', '看第一镜', '試写'), t('Refine', '改细节', '調整')]
  const lines = [
    t('I want a little red car to cross the snowy mountains.', '我想让一辆红色小车穿过雪山。', '赤い小さな車で雪山を越えたいな。'),
    t('Here’s the first shot. The camera follows the car.', '先看第一镜，镜头跟着小车走。', '最初のカットです。カメラが車を追います。'),
    t('Let’s try sunset. Slow the car down a little.', '换成日落，车再慢一点。', '夕暮れにして、車をもう少しゆっくり。'),
  ]
  return <figure className="create-example">
    <div className="create-screen">
      <AlpineScene time={time}/>
      <span className="create-badge"><Clapperboard size={15} aria-hidden/>{t('Example · 15s', '示例 · 15 秒', '作例 · 15 秒')}</span>
    </div>
    <figcaption>
      <div className="create-dialogue" aria-live="polite" aria-atomic="true">
        {lines.map((line, i) => <p key={i} aria-hidden={step !== i}>
          <b>{i === 1 ? 'Codex' : t('You', '你', 'あなた')}</b>
          <span>{line}</span>
        </p>)}
      </div>
      <div className="create-controls" role="group" aria-label={t('Example playback', '示例播放', '作例の再生')}>
        <button type="button" className="create-toggle" onClick={toggle} aria-label={control} title={control}>
          {ended ? <RotateCcw size={19} aria-hidden/> : playing ? <Pause size={17} fill="currentColor" aria-hidden/>
            : <Play size={17} fill="currentColor" aria-hidden/>}
        </button>
        {([0, 1, 2] as const).map(i => <button type="button" key={i} onClick={() => select(i)}
          className="create-chapter" aria-current={step === i ? 'step' : undefined}>
          <span aria-hidden><i style={{ transform: `scaleX(${Math.max(0, Math.min(1, time / 5 - i))})` }}/></span>
          {labels[i]}
        </button>)}
      </div>
    </figcaption>
  </figure>
}

function Prompt() {
  const { lang, t } = useShelf()
  const message = creationPrompt(lang)
  const text = useRef<HTMLParagraphElement>(null)
  const [expanded, setExpanded] = useState(false)
  const [status, setStatus] = useState<'ready' | 'copied' | 'manual'>('ready')
  function selectMessage() {
    if (!text.current) return
    text.current.focus()
    window.getSelection()?.selectAllChildren(text.current)
  }
  useEffect(() => {
    if (status === 'manual') selectMessage()
    if (status !== 'copied') return
    const timer = window.setTimeout(() => setStatus('ready'), 4500)
    return () => window.clearTimeout(timer)
  }, [status])
  async function copy() {
    try {
      await navigator.clipboard.writeText(message)
      setStatus('copied')
    } catch {
      if (status === 'manual') selectMessage()
      setExpanded(true)
      setStatus('manual')
    }
  }
  return <div className="create-prompt">
    <button className="create-copy" type="button" onClick={copy} aria-live="polite" aria-describedby="create-next">
      {status === 'copied' ? <><Check size={20} aria-hidden/>{t('Copied · Paste in Codex', '已复制，去 Codex 粘贴发送', 'コピー済み · Codex に貼り付け')}</>
        : <><Copy size={19} aria-hidden/>{t('Copy for Codex', '复制给 Codex', 'Codex 用にコピー')}</>}
    </button>
    <div className="create-next" id="create-next">
      <FolderOpen size={18} aria-hidden/>
      <p>{t('Open your project or a new folder in Codex. Paste the prompt and send it.',
        '用 Codex 打开已有工程或新文件夹，粘贴指令并发送。',
        '既存のプロジェクトか新しいフォルダーを Codex で開き、依頼文を貼り付けて送信します。')}</p>
    </div>
    <button className="create-disclose" type="button" aria-expanded={expanded} aria-controls="create-message"
      onClick={() => { setExpanded(!expanded); if (status === 'manual') setStatus('ready') }}>
      {expanded ? t('Hide prompt', '收起指令', '依頼文を閉じる') : t('View prompt', '查看指令', '依頼文を見る')}
      <ChevronDown size={15} aria-hidden/>
    </button>
    <div id="create-message" hidden={!expanded}>
      {status === 'manual' && <strong role="alert">{t('Copy the highlighted text manually.',
        '请手动复制选中的文字。', '選択された文章を手動でコピーしてください。')}</strong>}
      <p ref={text} tabIndex={-1}>{message}</p>
    </div>
  </div>
}

type ExampleProps = { active: HomeFilm | null; onExample: (film: HomeFilm) => void }

function ShortFilms({ onExample }: Pick<ExampleProps, 'onExample'>) {
  const { lang, t } = useShelf()
  return <div className="create-films" role="group" aria-labelledby="create-films-guide">
    <h2 id="create-films-guide">{t('Animations and their prompts', '动画案例与制作指令', 'アニメの作例と依頼文')}</h2>
    {homeFilms.map(film =>
      <button key={film.name} type="button" aria-haspopup="dialog" onClick={() => onExample(film)}>
        <span className="create-still">
          <img src={'./examples/' + film.file} alt=""/>
          <span><Play size={11} fill="currentColor" aria-hidden/>{film.seconds + t('s', ' 秒', ' 秒')}</span>
        </span>
        <span className="create-caption">{film.title[lang]}<small>{film.format}</small></span>
      </button>)}
  </div>
}

export function Create({ active, onExample }: ExampleProps) {
  const { lang, t } = useShelf()
  const title = creationTitle(lang)
  const lead = t('', '你想拍一个', 'どんな物語を')
  return <main className="create-main">
    <div className="create-intro">
      <h1 tabIndex={-1}>{lead && title.startsWith(lead) ? <><span>{lead}</span><span>{title.slice(lead.length)}</span></> : title}</h1>
      <p>{lang === 'zh' ? <>说出你的想法，Codex 帮你做成动画。<span>从第一镜开始，边看边改。</span></>
        : lang === 'ja' ? '作りたいアニメを Codex に伝えて、最初のカットを見ながら調整しましょう。'
        : 'Tell Codex what to animate. Watch the first shot and say what you’d like to change.'}</p>
    </div>
    <Example suspended={active !== null}/>
    <Prompt key={lang}/>
    <ShortFilms onExample={onExample}/>
  </main>
}
