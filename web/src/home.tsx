import { useEffect, useRef, useState } from 'react'
import GithubOutlined from '@ant-design/icons/es/icons/GithubOutlined'
import { ArrowRight, ArrowUpRight, Check, ChevronDown, Copy, Download, Play, RotateCcw, Volume2 } from 'lucide-react'
import { hashFor, initial, repoURL } from './library.ts'
import { drivePrompt, homeHref, paint } from './firstFilm.ts'
import type { Paint } from './firstFilm.ts'
import { manualHref } from './manuals.ts'
import { startHref } from './start.ts'
import { LanguagePicker, useShelf } from './ui.tsx'

declare const __AVT_DRIVE_HASHES__: Record<string, string>

const fileMode = location.protocol === 'file:'
const files = './examples/highland'
const external = { target: '_blank', rel: 'noopener noreferrer' }

function Film() {
  const { t, lang } = useShelf()
  const ref = useRef<HTMLVideoElement>(null)
  const [state, set] = useState<'poster' | 'watching' | 'done' | 'error'>('poster')
  const title = t('Next stop, the mountains', '下一站，雪山', '次は雪山へ')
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
  return <figure className="tour-film">
    <div className="tour-frame">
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
    </div>
    <figcaption><b>{title}</b><span><Volume2 size={15} aria-hidden/>{t('3D · English voice', '3D · 英文配音', '3D · 英語音声')}</span>
      <a href={files + '.mp4'} download="highland.mp4" aria-label={t('Download film', '下载示例短片', '作例をダウンロード')}><Download size={16}/></a>
    </figcaption>
    <span className="tour-sr" lang={lang}>{text}</span>
  </figure>
}

function TryIt() {
  const { t, lang } = useShelf()
  const [color, choose] = useState<Paint>('red')
  const [result, update] = useState<{ prompt: string; copied: boolean }>()
  const body = useRef<HTMLTextAreaElement>(null)
  const details = useRef<HTMLDetailsElement>(null)
  const [expanded, setExpanded] = useState(false)
  const prompt = drivePrompt(lang, color, __AVT_DRIVE_HASHES__, fileMode)
  const copied = result?.prompt === prompt && result.copied
  const tone = paint[color][lang]
  const next = fileMode
    ? t('Open that folder in Codex, then paste and send.', '用 Codex 打开这个文件夹，粘贴指令并发送。', 'そのフォルダーを Codex で開き、貼り付けて送信します。')
    : t('Paste into Codex in an empty folder. No coding needed.', '在 Codex 打开空文件夹，粘贴发送。无需写代码。', 'Codex で空のフォルダーを開き、貼り付けて送信します。')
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
  const label = t('Car color for your film', '你想要的车身颜色', '作りたい車の色')
  return <div className="tour-try">
    <div className="tour-colors" role="group" aria-label={label}>
      <span>{t('Your car', '新片车色', '作る車の色')}</span>
      {(Object.keys(paint) as Paint[]).map(key =>
        <button type="button" key={key} title={paint[key][lang]} aria-label={paint[key][lang]} aria-pressed={color === key}
          onClick={() => { choose(key); update(undefined) }}>
          <i style={{ backgroundColor: paint[key].hex }}>{key === color && <Check size={15} strokeWidth={3} aria-hidden/>}</i>
        </button>)}
      <strong>{paint[color][lang]}</strong>
    </div>
    <div className="tour-actions">
      <button className="tour-cta" onClick={copy}>
        {copied ? <Check size={19}/> : <Copy size={18}/>}
        {copied ? t('Prompt copied', '指令已复制', 'コピーしました') : t('Copy prompt for Codex', '复制给 Codex 的指令', 'Codex 用の依頼文をコピー')}
      </button>
      <button className="tour-sub" aria-controls="tour-prompt" aria-expanded={expanded} type="button" onClick={() => {
        details.current!.open = !details.current!.open
        if (details.current!.open) body.current?.focus()
      }}>{expanded ? t('Hide prompt', '收起指令', '閉じる') : t('See prompt', '查看指令', '依頼文を見る')} <ChevronDown size={15}/></button>
    </div>
    {fileMode && <p className="tour-offline">{t('Offline? Put both files in the new folder first.', '离线试做，请先把这两个文件放进同一个新文件夹。', 'オフラインでは先に次の 2 ファイルを新しいフォルダーに入れます。')}<br/>
      <a href={files + '.py'} download>highland.py</a> · <a href={files + '.mp4'} download>highland.mp4</a></p>}
    <p className="tour-hint" role="status">
      {copied ? next : result?.prompt === prompt
        ? t('Text selected. Use Copy or press Ctrl+C / ⌘C.', '已选中指令，点“复制”或按 Ctrl+C / ⌘C。', '選択済みです。「コピー」または Ctrl+C / ⌘C を使います。')
        : color === 'red' ? next
        : t('Codex will make the car ' + tone.toLowerCase() + ' in your new film.',
            '复制这条指令，Codex 会把新片里的车换成' + tone + '。',
            'この依頼文を使うと、新しい動画では車が' + tone + 'になります。')}
    </p>
    <details ref={details} id="tour-prompt" onToggle={event => setExpanded(event.currentTarget.open)} className="tour-prompt">
      <summary>{t('Prompt', '指令', '依頼文')}</summary>
      <textarea ref={body} spellCheck={false} readOnly rows={8} value={prompt}
        aria-label={t('Prompt for Codex', '给 Codex 的指令', 'Codex への依頼文')}/>
    </details>
  </div>
}

export function Home() {
  const { lang, index, t } = useShelf()
  const library = hashFor({ ...initial, lang })
  const guide = startHref(lang)
  const steps = [
    ['idea', t('Open a blank folder', '打开一个空文件夹', '空のフォルダーを開く'),
      t('Create a folder for this film and open it in Codex. Your files stay there.', '给短片建个新文件夹，用 Codex 打开。作品和工具库各自存放。', '作品専用のフォルダーを用意し、Codex で開きます。ツール集とは別に保存できます。')],
    ['camera', t('Send the prompt', '把指令发给 Codex', '依頼文を送る'),
      t('Choose a car color and paste the prompt. Codex checks for Blender and FFmpeg and asks before installing.', '选好车身颜色，复制并发送指令。Codex 会检查 Blender 和 FFmpeg，缺软件时先问你再安装。', '色を選び、依頼文をコピーして送信。Codex が Blender と FFmpeg を確認し、インストール前に許可を求めます。')],
    ['movie', t('Watch and revise', '看成片，接着改', '動画を見て調整する'),
      t('Open the MP4. Want a wider shot? Say “Pull the camera back so I can see the peaks.”', '打开 MP4 看效果。想多看点风景，就说“镜头退远一点，让我看到山顶”。', 'MP4 を再生します。景色をもっと入れたいときは「山頂が見えるように少しカメラを引いて」と頼めます。')],
  ]
  const browse = t('Browse library', '浏览工具库', 'ツール一覧')
  return <div className="tour">
    <header className="tour-nav tour-wrap">
      <a className="brand" href={homeHref(lang)}><img src="./assets/mark.svg" width="38" height="38" alt=""/>Agent Video Toolkit</a>
      <nav>
        <a href={library}>{browse}</a>
        <a href={guide}>{t('Getting started', '新手指南', 'はじめに')}</a>
        <LanguagePicker/>
        <a className="tour-gh" href={repoURL} aria-label="GitHub" {...external}><GithubOutlined/><span>GitHub</span><ArrowUpRight size={15}/></a>
      </nav>
    </header>
    <main className="tour-wrap">
      <section className="tour-intro">
        <div className="tour-lead">
          <div className="tour-eyebrow"><i/>{t('Open-source video toolkit', '开源视频制作工具库', 'オープンソースの映像制作ツール集')}</div>
          <h1>{t('Your idea,', '说出你的想法，', 'ひとことから、')}<br/>
            <em>{t('in motion.', '让 AI 拍成短片。', '一本の動画へ。')}</em></h1>
          <p>{t('Tell an AI agent like Codex what to make. It uses this toolkit to build the scene, add sound and export a video on your computer.',
            '告诉 Codex 这样的 AI 助手你想拍什么。它会用这里的工具和制作方法，在你的电脑上搭场景、加配音、剪成片。',
            '作りたい映像を Codex などの AI エージェントに伝えます。このツール集を使い、手元のパソコンでシーンを作り、音を付けて動画に仕上げます。')}</p>
        </div>
        <Film/>
        <TryIt/>
      </section>
      <section className="tour-how">
        <div className="tour-head">
          <h2>{t('Your first film in three steps', '三步做出你的第一条短片', '3 ステップで作る最初の動画')}</h2>
          <a href={guide}>{t('New to Codex?', '还没用过 Codex？', 'Codex を初めて使う方へ')}<ArrowRight size={16}/></a>
        </div>
        <ol>{steps.map(([art, title, copy], i) =>
          <li key={art}><img src={'./examples/' + art + '.webp'} alt="" width="114" height="114"/>
            <div><h3><span>0{i + 1}</span>{title}</h3><p>{copy}</p></div></li>)}</ol>
      </section>
      <section className="tour-more">
        <div><h2>{t('Start your own story', '接下来，拍你自己的故事', '次は、自分の物語を')}</h2>
          <p>{t('Start with a storyboard, keep each shot editable and assemble your final cut.', '用模板安排分镜，逐镜修改，再把画面、声音和字幕合成一集。', 'テンプレートで絵コンテを作り、カットごとに直し、音や字幕を合わせて一話に仕上げます。')}</p>
          <a href={startHref(lang, 'project')}>{t('Create a project', '创建自己的工程', 'プロジェクトを作る')}<ArrowRight size={16}/></a></div>
        <div><h2>{t('Explore the toolkit', '需要别的工具？', 'ツールを探す')}</h2>
          <p>{t('Browse tools, assets, recipes and test reports across ' + index.categories.size + ' stages of production.',
            '从 ' + index.categories.size + ' 个制作环节里，查找工具、素材、制作方法和实测报告。', index.categories.size + ' の制作工程から、ツール、素材、手順、検証結果を探せます。')}</p>
          <a href={library}>{browse}<ArrowRight size={16}/></a></div>
      </section>
    </main>
    <footer className="tour-wrap"><span>Agent Video Toolkit</span>
      <a href={manualHref(lang)}>{t('Manuals', '使用手册', 'マニュアル')}</a>
      <a href={files + '.py'} download>{t('3D source', '3D 示例源码', '3D 作例のコード')}</a>
      <a href="./licenses.txt">{t('Licenses', '许可与致谢', 'ライセンス')}</a>
    </footer>
  </div>
}
