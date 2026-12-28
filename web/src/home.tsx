import { useEffect, useRef, useState } from 'react'
import { ArrowUpRight, Check, ChevronDown, Copy, Download, LibraryBig, Play, RotateCcw, Volume2 } from 'lucide-react'
import { repoURL } from './library.ts'
import { drivePrompt, homeFilms, paperPlanePrompt } from './firstFilm.ts'
import type { HomeFilm } from './firstFilm.ts'
import { developerLabel } from './labels.ts'
import { Create } from './create.tsx'
import { ExampleDialog } from './exampleDialog.tsx'
import { LanguagePicker, useShelf } from './ui.tsx'

declare const __AVT_DRIVE_HASHES__: Record<string, string>

const fileMode = location.protocol === 'file:'
const files = './examples/highland'
const paperPage = './examples/paper-plane.html'
const external = { target: '_blank', rel: 'noopener noreferrer' }

function Camper({ title }: { title: string }) {
  const { t, lang } = useShelf()
  const ref = useRef<HTMLVideoElement>(null)
  const [state, set] = useState<'poster' | 'watching' | 'done' | 'error'>('poster')
  const text = t('Ready? Next stop, the mountains!', '准备好了吗？下一站，雪山！', '準備はいい？ 次は雪山だよ！')
  useEffect(() => {
    const video = ref.current
    if (!video || !window.VTTCue) return
    const track = video.textTracks[0] || video.addTextTrack('captions', 'CC')
    const cue = new VTTCue(.43, 3.42, text)
    track.addCue(cue)
    track.mode = 'showing'
    return () => track.removeCue(cue)
  }, [text])
  const play = async () => {
    try {
      const player = ref.current!
      player.currentTime = 0
      await player.play()
    } catch { set('error') }
  }
  const watch = state === 'watching'
  return <>
    <video ref={ref} src={files + '.mp4'} poster={files + '.jpg'} playsInline preload="none"
      controls={watch} aria-label={title} onPlay={() => set('watching')} onEnded={() => set('done')}
      onError={() => set('error')} />
    {!watch && <div className="tour-play">
      {state === 'error' ? <a href={files + '.mp4'} download><Download size={18}/>{t('Download the MP4', '下载 MP4 播放', 'MP4 をダウンロード')}</a> :
        <button type="button" onClick={play} aria-label={state === 'done' ? t('Replay', '重播', 'もう一度見る') :
          t('Play the 4-second film with sound', '播放 4 秒有声示例', '音声付きの作例を 4 秒再生')}>
          <span className="tour-play-icon">{state === 'done' ? <RotateCcw/> : <Play fill="currentColor" size={20}/>}</span>
          <span>{state === 'done' ? t('Replay', '重播', 'もう一度見る') : t('Play with sound', '播放有声示例', '音声付きで再生')}</span>
          <span className="tour-duration">0:04</span>
        </button>}
    </div>}
    <span className="tour-sr" lang={lang}>{text}</span>
  </>
}

function Film({ example }: { example: HomeFilm }) {
  const { t, lang } = useShelf()
  const plane = example.name === 'plane'
  const title = example.title[lang]
  const open = t('Open in new tab', '新标签页打开', '別タブで開く')
  const download = t('Download film', '下载示例短片', '作例をダウンロード')
  return <figure className="tour-film">
    <div className="tour-frame">
      {plane ? <iframe title={title} src={paperPage + '?embed#' + lang}/> : <Camper title={title}/>}
    </div>
    <figcaption>
      <span><Volume2 size={15} aria-hidden/>{plane
        ? t('2D · Music', '2D · 配乐', '2D · 音楽')
        : t('3D · English voice & music', '3D · 英文配音与配乐', '3D · 英語音声と音楽')}</span>
      {plane ? <a href={paperPage + '#' + lang} {...external} aria-label={open} title={open}><ArrowUpRight size={17}/></a>
        : <a href={files + '.mp4'} download="highland.mp4" aria-label={download} title={download}><Download size={16}/></a>}
    </figcaption>
  </figure>
}

function TryIt({ example }: { example: HomeFilm }) {
  const plane = example.name === 'plane'
  const { t, lang } = useShelf()
  const [result, update] = useState<{ prompt: string; copied: boolean }>()
  const body = useRef<HTMLTextAreaElement>(null)
  const details = useRef<HTMLDetailsElement>(null)
  const [expanded, setExpanded] = useState(false)
  const prompt = plane ? paperPlanePrompt(lang) : drivePrompt(lang, __AVT_DRIVE_HASHES__, fileMode)
  const copied = result?.prompt === prompt && result.copied
  const copy = async () => {
    try {
      await navigator.clipboard.writeText(prompt)
      update({ prompt, copied: true })
    } catch {
      if (body.current?.value !== prompt) return
      details.current!.open = true
      body.current.focus()
      body.current.select()
      update({ prompt, copied: false })
    }
  }
  return <div className="tour-try">
    <div className="tour-actions">
      <button className="tour-cta" onClick={copy}>
        {copied ? <Check size={19}/> : <Copy size={18}/>}
        {copied ? t('Prompt copied', '指令已复制', 'コピーしました') : t('Copy prompt for Codex', '复制给 Codex 的指令', 'Codex 用の依頼文をコピー')}
      </button>
      <button className="tour-sub" aria-controls="tour-prompt" aria-expanded={expanded} type="button" onClick={() => {
        details.current!.open = !details.current!.open
        if (details.current!.open) body.current?.focus()
      }}>{expanded ? t('Hide prompt', '收起指令', '依頼文を閉じる') : t('View prompt', '查看指令', '依頼文を見る')} <ChevronDown size={15}/></button>
    </div>
    <p className="tour-hint" role="status">
      {expanded && result?.prompt === prompt && !copied
        ? t('Text selected. Use Copy or press Ctrl+C / ⌘C.', '已选中指令，点“复制”或按 Ctrl+C / ⌘C。', '選択済みです。「コピー」または Ctrl+C / ⌘C を使います。')
        : t('Open an empty folder in Codex, then paste and send the prompt.', '用 Codex 打开空文件夹，粘贴指令并发送。', 'Codex で空のフォルダーを開き、依頼文を貼り付けて送信します。')}
    </p>
    <details ref={details} id="tour-prompt" onToggle={event => {
      setExpanded(event.currentTarget.open)
      if (!event.currentTarget.open && !copied) update(undefined)
    }} className="tour-prompt">
      <summary>{t('Prompt', '指令', '依頼文')}</summary>
      <textarea ref={body} spellCheck={false} readOnly rows={8} value={prompt}
        aria-label={t('Prompt for Codex', '给 Codex 的指令', 'Codex への依頼文')}/>
    </details>
    {!fileMode && <a className="tour-source" href={plane ? paperPage : files + '.py'} download>
      <Download size={15} aria-hidden/>{plane ? t('2D source', '2D 示例源码', '2D 作例のコード') : t('3D source', '3D 示例源码', '3D 作例のコード')}
    </a>}
  </div>
}

function ExampleContent({ example }: { example: HomeFilm }) {
  return <div className="tour-example">
    <Film example={example}/>
    <TryIt example={example}/>
  </div>
}

export function HighlandExample() {
  const { t } = useShelf()
  const [loaded, setLoaded] = useState(false)
  return <details className="tour" onToggle={event => {
    if (event.target !== event.currentTarget) return
    if (event.currentTarget.open) setLoaded(true)
    else event.currentTarget.querySelector('video')?.pause()
  }}>
    <summary>{t('3D camper example', '3D 小车示例', '車の3D作例')}<ChevronDown size={16} aria-hidden/></summary>
    {loaded && <ExampleContent example={homeFilms[0]}/>}
  </details>
}

export function Home({ openDevelopers, browse }: { openDevelopers: () => void; browse: () => void }) {
  const { lang, t } = useShelf()
  const [active, setActive] = useState<HomeFilm | null>(null)
  return <div className="start-page home-page">
    <header className="topbar">
      <div className="limit bar-content">
        <div className="brand"><img src="./assets/mark.svg" width="36" height="36" alt=""/>
          <span>Agent Video Toolkit</span>
        </div>
        <nav className="top-actions">
          <button className="home-browse" type="button" onClick={browse}>
            <LibraryBig size={17} aria-hidden/>{t('Browse library', '浏览工具库', 'ツール一覧')}
          </button>
          <LanguagePicker/>
        </nav>
      </div>
    </header>
    <Create active={active} onExample={setActive}/>
    {active && <ExampleDialog example={active} onClose={() => setActive(null)}>
      <div className="tour"><ExampleContent example={active}/></div>
    </ExampleDialog>}
    <footer className="home-footer">
      <button type="button" onClick={openDevelopers}>{developerLabel[lang]}</button>
      <a href={repoURL} {...external}>GitHub</a>
      <a href="./licenses.txt" {...external}>{t('Licenses', '许可与致谢', 'ライセンス')}</a>
    </footer>
  </div>
}
