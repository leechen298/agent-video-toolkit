import { useEffect, useRef, useState } from 'react'
import type { MouseEventHandler, ReactNode } from 'react'
import {
  ArrowLeft, ArrowRight, ArrowUpRight, Check, Copy,
  Download, FileArchive, FolderOpen, FolderTree, LibraryBig, Play, TextSelect,
} from 'lucide-react'
import { homeHref } from './firstFilm.ts'
import { repoURL } from './library.ts'
import { startTopics } from './manuals.ts'
import { Topic } from './topic.tsx'
import { LanguagePicker, useShelf } from './ui.tsx'
import {
  nextPrompt, previewPath, projectPrompt, prompts, startHref, startTitle, steps, validName,
} from './start.ts'
import type { Moment, Project, Step } from './start.ts'
import { TemplateTree } from './startTree.tsx'
import { episodePath } from './startFolders.ts'

type Visit = MouseEventHandler<HTMLAnchorElement>
const external = { rel: 'noopener noreferrer', target: '_blank' }
const links = {
  app: 'https://learn.chatgpt.com/docs/app',
  account: 'https://help.openai.com/en/articles/11369540-using-codex-with-your-chatgpt-plan',
  python: 'https://www.python.org/downloads/',
  blender: 'https://www.blender.org/download/',
  ffmpeg: 'https://ffmpeg.org/download.html',
}

function HelpLink({ href, children }: { href: string; children: ReactNode }) {
  return <a className="start-help" href={href} {...external}>{children}<ArrowUpRight size={14} aria-hidden/></a>
}

function Next({ step, visit, children }: { step: Step; visit: Visit; children: ReactNode }) {
  const { lang } = useShelf()
  return <a className="start-primary" href={startHref(lang, step)} onClick={visit}>
    {children}<ArrowRight size={17} aria-hidden/>
  </a>
}

function DownloadTemplate() {
  const { t } = useShelf()
  return <a className="start-download" href="./downloads/video-project.zip" download="video-project.zip">
    <Download size={16} aria-hidden/>{t('Download blank project ZIP', '下载空白工程 ZIP', '空のプロジェクト ZIP をダウンロード')}
  </a>
}

// The motif mirrors the example shot. It is decorative, not a promised preview.
function PaperPlane() {
  return <svg className="start-plane" viewBox="0 0 360 150" fill="none" aria-hidden="true">
    <defs>
      <linearGradient id="start-light" x1="0" x2="0" y1="0" y2="1">
        <stop stopColor="#ffe4af"/><stop offset="1" stopColor="#ff996a"/>
      </linearGradient>
    </defs>
    <circle cx="264" cy="99" r="75" fill="url(#start-light)"/>
    <path d="m48 150 33-20 20 8 46-30 55 18 47-26 35 11 51-39 40 24v54" fill="#616977"/>
    <path d="m108 150 50-23 24 7 38-27 48 19 37-21 59 12v33" fill="#383f4c"/>
    <path d="m210 158 56-26 16 5 52-28 45 15v34" fill="#252a34"/>
    <path d="M7 106c63 17 126-32 94-45-36-15-39 59 69 21" stroke="#FFD9C0" strokeWidth="1.5" strokeDasharray="5 6" strokeLinecap="round"/>
    <path d="m147 50 156-27-94 62z" fill="#ffb372"/>
    <path d="m182 66 121-43-95 56-12 22z" fill="#b33910"/>
    <path d="m196 101 4-29 103-49z" fill="#7d2c12"/>
    <path d="m200 72 103-49-52 75z" fill="#ff672d"/>
    <path d="m182 66 121-43-103 49" fill="#dd4516"/>
  </svg>
}

function Ready({ visit }: { visit: Visit }) {
  const { lang, t } = useShelf()
  return <div className="start-columns">
    <section className="start-panel">
      <h2>{t('I’m starting from zero', '我从零开始', '初めて使う')}</h2>
      <p>{t(
        'All you need to begin is a computer, a browser and internet access. No coding, Git or terminal required.',
        '准备好能上网的电脑和浏览器就可以开始。无需编程、Git 或命令行。',
        'インターネットにつながるパソコンとブラウザから始められます。プログラミング、Git、端末の操作は不要です。')}</p>
      <ol className="start-instructions">
        <li>
          <HelpLink href={links.app}>{t('Open the official app guide', '打开官方应用指南', '公式アプリガイドを開く')}</HelpLink>
          <p>{t(
            'Choose ChatGPT for your version of macOS or Windows. On Linux, check preview availability first. Download and follow the installation steps for your system.',
            '按 macOS 或 Windows 系统选择对应的 ChatGPT 桌面应用。Linux 用户先确认预览版是否可用。下载后按系统对应的步骤安装。',
            'macOS または Windows に対応する ChatGPT デスクトップアプリを選びます。Linux はプレビュー版を利用できるか先に確認します。ダウンロードして OS ごとの手順でインストールします。')}</p>
        </li>
        <li>
          <HelpLink href={links.account}>{t('Check your account and access', '核对账号和使用权限', 'アカウントと権限を確認する')}</HelpLink>
          <p>{t(
            'Open the app, sign in or create a ChatGPT account. Choose Codex in the sidebar. If it is missing, check your plan or ask your workspace admin about access.',
            '打开应用，登录或注册 ChatGPT 账号，在侧栏选择 Codex。若找不到，检查方案是否支持，或请工作区管理员核实权限。',
            'アプリを開き、ChatGPT アカウントでログインまたは新規登録し、サイドバーで Codex を選びます。表示されない場合はプランやワークスペースの権限を確認します。')}</p>
        </li>
        <li>
          <strong>{t('Find the local folder chooser', '找到选择本机文件夹的入口', 'ローカルのフォルダー選択を確認する')}</strong>
          <p>{t(
            'In Codex, choose Open folder. Where supported use Ctrl+O or ⌘O on a Mac. Once the folder chooser appears, continue below to see which folder to allow.',
            '在 Codex 选“打开文件夹”。支持快捷键时可按 Ctrl+O，Mac 用 ⌘O。看到选择窗口就可以继续。下一步会说明该开放哪个文件夹。',
            'Codex で「フォルダーを開く」を選びます。対応環境では Ctrl+O、Mac では ⌘O が使えます。選択画面が出たら次に進んで、どのフォルダーを許可するか確認します。')}</p>
        </li>
      </ol>
      <Next step="project" visit={visit}>{t('Set up my project', '设置我的工程', 'プロジェクトを設定する')}</Next>
    </section>
    <aside className="start-tips">
      <div className="start-skip">
        <a href={startHref(lang, 'project')} onClick={visit}>
          {t('I have Codex', '我已有 Codex', 'Codex を使っている')}<ArrowRight size={17} aria-hidden/>
        </a>
        <p>{t('Go straight to the project prompt.', '直接查看创建工程的提示词。', 'プロジェクト作成の依頼文に進みます。')}</p>
      </div>
      <section className="start-panel start-toolbox">
      <h2>{t('What else should I install?', '还需要装什么？', 'ほかに必要なソフトは？')}</h2>
      <p>{t(
        'For planning and a browser preview from the blank ZIP, you can start without extra software. The ZIP contains no installers or models.',
        '用空白 ZIP 做策划和浏览器预演，可以先不装其他软件。ZIP 不含安装包或模型。',
        '空の ZIP で企画やブラウザでの試写をするだけなら、追加のソフトは不要です。ZIP にインストーラーやモデルは含まれません。')}</p>
      <dl>
        <dt><HelpLink href={links.python}>Python 3.11+</HelpLink></dt>
        <dd>{t('Create from the full toolkit or run project checks.', '用完整工具库生成工程、运行工程检查。', 'ツールキット一式からの作成やプロジェクトの検査に使います。')}</dd>
        <dt><HelpLink href={links.blender}>Blender</HelpLink></dt>
        <dd>{t('Model, animate and render in 3D.', '制作三维模型、动画和渲染。', '3D のモデリング、アニメーション、レンダーに使います。')}</dd>
        <dt><HelpLink href={links.ffmpeg}>FFmpeg + ffprobe</HelpLink></dt>
        <dd>{t('Export video and inspect audio, subtitles and timing.', '导出视频，检查音轨、字幕和时长。', '動画を書き出し、音声、字幕、長さを確認します。')}</dd>
      </dl>
      <p className="start-note">{t(
        'Let Codex check what is installed before you choose an official download for your system and processor. Authorize only what you need.',
        '让 Codex 先核对已装版本，再按系统和处理器选官方提供的下载方式。只授权当前需要的操作。',
        'まず Codex に導入済みの版を確認してもらい、OS とプロセッサーに合う公式の入手方法を選びます。必要な操作だけを許可してください。')}</p>
      </section>
    </aside>
  </div>
}

function PromptBox({ text }: { text: string }) {
  const { t } = useShelf()
  const area = useRef<HTMLTextAreaElement>(null)
  const [result, setResult] = useState<{ text: string; copied: boolean }>()
  function select() {
    area.current?.focus()
    area.current?.select()
    setResult({ text, copied: false })
  }
  async function copy() {
    try {
      await navigator.clipboard.writeText(text)
      setResult({ text, copied: true })
    } catch {
      if (area.current?.value === text) select()
    }
  }
  return <div className="start-prompt">
    <textarea readOnly ref={area} aria-label={t('Prompt for Codex', '给 Codex 的提示词', 'Codex への依頼文')}
      autoComplete="off" spellCheck={false} rows={text.length > 330 ? 11 : 7} value={text}/>
    <div className="start-copy-actions">
      <button className="start-primary" type="button" onClick={copy}>
        <Copy size={16} aria-hidden/>{t('Copy prompt', '复制提示词', '依頼文をコピー')}
      </button>
      <button className="start-quiet-link" type="button" onClick={select}>
        <TextSelect size={16} aria-hidden/>{t('Select all', '全选', 'すべて選択')}
      </button>
    </div>
    <p className="start-copy-status" role="status">{result?.text === text && (result.copied
      ? <><Check size={15} aria-hidden/>{t('Copied. Paste into the Codex chat box.', '已复制，粘贴到 Codex 对话框。', 'コピーしました。Codex の入力欄に貼り付けてください。')}</>
      : t('Selected. Press Ctrl+C or ⌘C, or tap Copy.', '已全选。按 Ctrl+C 或 ⌘C，也可以点“复制”。', '選択しました。Ctrl+C、⌘C、または「コピー」を使ってください。'))}</p>
  </div>
}

function Choice({ active, onChoose, children }: { active: boolean; onChoose: () => void; children: ReactNode }) {
  return <button className="start-option" type="button" aria-pressed={active} onClick={onChoose}>{children}</button>
}

function ProjectStep({ project, change, visit }: {
  project: Project
  change: (patch: Partial<Project>) => void
  visit: Visit
}) {
  const { lang, t } = useShelf()
  const full = project.source === 'toolkit'
  const valid = validName(project.name)
  const optional = t('Optional', '可选', '任意')
  const common = { spellCheck: false, autoComplete: 'off', autoCapitalize: 'off' }
  return <section className="start-panel start-project">
    <h2>{t('Which download do you have?', '你下载了哪一种？', 'どちらをダウンロードしましたか？')}</h2>
    <p>{t(
      'Already have a project? Open it in Codex and share your idea. For a new project, either download works. Codex can choose a working title and add shots or episodes as needed.',
      '已有工程就直接在 Codex 打开，说说你的创意。新工程用下面任一种方式都可以。暂时没想好名字也没关系，Codex 可以先取个临时名字，按需加镜头、加集。',
      '既存の作品なら Codex で開いてアイデアを伝えましょう。新規ならどちらの方法でも始められます。仮のタイトルを付けたり、カットや話を追加したりする作業は Codex に任せられます。')}</p>
    <div className="start-choice" role="group" aria-label={t('Download type', '下载类型', 'ダウンロードの種類')}>
      <Choice active={full} onChoose={() => change({ source: 'toolkit' })}>
        <LibraryBig size={19} aria-hidden/>{t('I have the full toolkit', '我有完整工具库', 'ツールキット一式がある')}
      </Choice>
      <Choice active={!full} onChoose={() => change({ source: 'zip' })}>
        <FileArchive size={19} aria-hidden/>{t('I only downloaded the blank project', '我只下载了空白工程', '空のプロジェクトだけをダウンロードした')}
      </Choice>
    </div>
    <div className="start-setup">
      <div className="start-fields">
        {full ? <>
          <p><HelpLink href={repoURL}>GitHub · Code → Download ZIP</HelpLink> {t(
            'Unzip the full toolkit and open docs/index.html. The toolkit folder contains avt, templates/ and docs/.',
            '解压完整工具库，打开 docs/index.html。工具库的最外层文件夹里同时有 avt、templates/ 和 docs/。',
            '一式を展開し、docs/index.html を開きます。avt、templates/、docs/ が並ぶのがツールキットのフォルダーです。')}</p>
          <p className="start-note"><FolderOpen size={18} aria-hidden/>{t(
            'Outside the toolkit, create a writable folder such as My animations. Open that parent in Codex. Leave the new film folder for Codex to create.',
            '在工具库外新建一个可写的文件夹，如“我的动画”。在 Codex 里打开这个父文件夹。作品本身的文件夹留给 Codex 创建。',
            'ツールキットの外に「自分のアニメ」など書き込み可能なフォルダーを作り、この親フォルダーを Codex で開きます。作品のフォルダーは Codex に作ってもらいます。')}</p>
        </> : <>
          <DownloadTemplate/>
          <p>{t(
            'Extract video-project.zip outside the toolkit. Look for the folder with AGENTS.md and START-HERE.html. Open START-HERE.html for the offline guide.',
            '在工具库外解压 video-project.zip，找到同时含 AGENTS.md 和 START-HERE.html 的文件夹。双击 START-HERE.html 可离线读指南。',
            'ツールキットの外で video-project.zip を展開し、AGENTS.md と START-HERE.html が並ぶフォルダーを探します。START-HERE.html でガイドをオフラインで読めます。')}</p>
          <p className="start-note"><FolderOpen size={18} aria-hidden/>{t(
            'Open that folder directly in Codex. No full toolkit or second project needed.',
            '在 Codex 里直接打开这个文件夹，无需完整工具库，也不用再建一层工程。',
            'そのフォルダーを Codex で直接開きます。ツールキット一式や別のプロジェクトは不要です。')}</p>
        </>}
        <label>{t('Story idea', '创意', '物語の案')} <small>{optional}</small>
          <textarea {...common} id="start-idea" rows={2} maxLength={500} value={project.idea}
            placeholder={t('An orange paper plane glides over the rooftops.', '一架橙色纸飞机掠过屋顶。', 'オレンジの紙飛行機が屋根の上を飛ぶ。')}
            onChange={e => change({ idea: e.target.value })}/>
        </label>
        <label>{t('Project name', '作品名', '作品名')} <small>{optional}</small>
          <input {...common} id="start-name" value={project.name} maxLength={80}
            aria-invalid={!valid} aria-describedby={valid ? undefined : 'start-name-error'}
            onChange={e => change({ name: e.target.value })}/>
        </label>
        {!valid && <p id="start-name-error" className="start-error" role="alert">{t(
          'Use a short folder name starting with a letter or number. Try Paper Flight. Leave out paths, reserved names and trailing spaces or dots.',
          '用文字或数字开头的简短名称，如“屋顶纸飞机”。不要包含路径、系统保留名、末尾空格或句点。',
          '文字または数字で始まる短い名前にします。例は「屋根と紙飛行機」です。パス、予約名、末尾の空白やピリオドを避けてください。')}</p>}
      </div>
      <div className="start-handoff">
        <h3>{t('Send this to Codex', '把这段话发给 Codex', 'この依頼文を Codex に送る')}</h3>
        <p>{t(
          'This page only writes text. It does not save or send your entries. Review the text before pasting the message in your local Codex chat.',
          '网页只生成文字，不保存或发送你的输入。确认内容后，粘贴到 Codex 本地项目的对话框里发送。',
          'ここでは文章を作るだけで、入力は保存も送信もしません。内容を確認し、Codex のローカルプロジェクトの入力欄に貼り付けて送信してください。')}</p>
        {valid ? <PromptBox text={projectPrompt(lang, project)}/> :
          <p className="start-error">{t('Fix the name to see your prompt.', '改好作品名后就会显示提示词。', '作品名を修正すると依頼文が表示されます。')}</p>}
        <div className="start-after">
          <strong>{t('After Codex replies', '收到 Codex 回复后', 'Codex の返信後')}</strong>
          <p>{full ? t(
            'Open the new folder in Codex and discuss the first shot.',
            '在 Codex 里打开新工程，聊聊第一镜怎么拍。',
            '新しいフォルダーを Codex で開き、最初のカットを相談します。')
            : t('Stay in the unzipped copy and discuss the first shot.',
              '留在解压出的副本里，聊聊第一镜怎么拍。',
              '展開したコピーを開いたまま、最初のカットを相談します。')}</p>
          <Next step="preview" visit={visit}>{t('Try a 5-second preview', '试做 5 秒预演', '5 秒の試写へ')}</Next>
        </div>
      </div>
    </div>
  </section>
}

function Followup() {
  const { lang, t } = useShelf()
  const [key, setPrompt] = useState<Moment>('preview')
  const labels = {
    preview: t('First 5 seconds', '首镜 5 秒预演', '最初の 5 秒'),
    feedback: t('Request a change', '反馈修改', '修正を頼む'),
    resume: t('Resume tomorrow', '明天继续', '翌日に再開'),
    produce: t('Make the final shots', '制作正式镜头', '本番を制作'),
    confirm: t('Approve a shot', '确认镜头定稿', 'カットを確定'),
    delivery: t('Export the film', '导出成片', '完成映像を書き出す'),
    recover: t('Test recovery', '演练恢复', '復元テスト'),
    cleanup: t('Check before cleanup', '清理前核对', '整理前の確認'),
  }
  const notes = {
    preview: t(
      'Adapt the example if you have your own story. When Codex replies, open the file in your browser. Press Play and Replay to check the plane dips and climbs.',
      '有自己的故事时可替换示例创意。等 Codex 回复后，用浏览器打开这个文件，点播放、重播，观察纸飞机俯冲再爬升。',
      '自分の物語に合わせて例を書き換えられます。返信が届いたらブラウザでファイルを開き、再生とリプレイで紙飛行機の下降と上昇を確認します。'),
    feedback: t('Describe a visible change and when it happens. Compare both versions before choosing.', '说清楚哪一秒、哪里要改。对比两个版本后再选。', '何秒目のどこを変えるか伝え、両方の版を見比べてから選びます。'),
    resume: t('Open the same project folder in Codex, start a new chat and send this message.', '在 Codex 打开同一个作品文件夹，新建聊天，发送这段话。', '同じ作品フォルダーを Codex で開き、新しいチャットで送ります。'),
    produce: t('Watch the cut and decide if the two movements connect before the final render.', '先看试剪，确认两个动作接得上，再做正式渲染。', '本番レンダーの前に試写を見て、二つの動きが自然につながるか確認します。'),
    confirm: t(
      'Send this only after watching and approving the final shot. The HTML preview is a rehearsal.',
      '先看完正式镜头，满意后再发送。HTML 只是预演。',
      '本番カットを最後まで視聴し、承認できたときだけ送ります。HTML は試写用です。'),
    delivery: t('Once all shots are approved, check the complete export in a player. Ask for the exact file link.', '所有镜头定稿后，用播放器看完整成片。让 Codex 给出文件链接。', '全カット確定後に完成映像を通して再生し、ファイルへのリンクをもらいます。'),
    recover: t(
      'Rebuilding requires your production methods, inputs and actual checks. A template alone cannot restore your work. Keep a separate backup.',
      '需提供实际做法、输入和检查记录，模板本身无法自动恢复作品。另做备份。',
      '復元には実際の制作手順、入力、検査記録が必要です。テンプレートだけでは復元できません。別にバックアップを保管します。'),
    cleanup: t(
      'This asks only for a list. Check each item yourself and keep anything still needed. Never clear Processing/ just because a shot was exported.',
      '这一步只列清单。逐项决定，需要的继续保留。导出过镜头也不能直接清空 Processing/。',
      'ここでは一覧だけを依頼します。一つずつ判断し、必要なものは残します。書き出し済みでも Processing/ を丸ごと消さないでください。'),
  }
  const path = key === 'preview' ? previewPath : key === 'delivery' ? episodePath + '/Delivery/' : ''
  return <section className="start-panel">
    <h2>{t('Keep working in your project', '在个人工程里继续创作', '自分のプロジェクトで制作する')}</h2>
    <p>{t(
      'Open your project folder in Codex. Pick a task and paste its prompt into the chat. Replace the paper plane example with your own story.',
      '在 Codex 打开自己的作品文件夹。选一项任务，把提示词粘贴到对话框里。可以把纸飞机的例子换成自己的故事。',
      'Codex で作品フォルダーを開き、作業を選んで依頼文をチャットに貼り付けます。紙飛行機の例は自分の物語に置き換えられます。')}</p>
    <div className="start-work">
      <div className="start-tasks" role="group" aria-label={t('Choose a task', '选择任务', '作業を選択')}>
        {prompts.map((id, i) => <Choice key={id} active={id === key} onChoose={() => setPrompt(id)}>
          <span aria-hidden>{'0' + (i + 1)}</span>{labels[id]}
        </Choice>)}
      </div>
      <div>
        <h3 aria-live="polite"><Play size={17} aria-hidden/>{labels[key]}</h3>
        <PromptBox key={key} text={nextPrompt(lang, key)}/>
        <p className="start-note">{notes[key]}</p>
        {path && <code className="start-path">{path}</code>}
      </div>
    </div>
  </section>
}

export function StartView({ step, visit, close }: { step: Step; visit: Visit; close: () => void }) {
  const { lang, t } = useShelf()
  const page = useRef<HTMLDivElement>(null)
  useEffect(() => {
    page.current?.querySelector('h1')?.focus({ preventScroll: true })
    window.scrollTo(0, 0)
  }, [step])
  return <div className="start-page" ref={page} onKeyDown={e => {
    if (e.key !== 'Escape' || e.defaultPrevented || e.nativeEvent.isComposing) return
    if (e.target instanceof Element && e.target.closest('input,textarea,.ant-select')) return
    close()
  }}>
    <header className="topbar">
      <div className="limit bar-content">
        <a className="brand" href={homeHref(lang)} onClick={visit} aria-label="Agent Video Toolkit">
          <img src="./assets/mark.svg" width="36" height="36" alt=""/>
          <span>Agent Video Toolkit</span>
        </a>
        <nav className="top-actions">
          <button className="start-return" onClick={close}>
            <ArrowLeft size={16} aria-hidden/><span>{t('Browse library', '浏览工具库', 'ツール一覧')}</span>
          </button>
          <LanguagePicker/>
        </nav>
      </div>
    </header>
    <ProjectGuide step={step} visit={visit}/>
  </div>
}

function ProjectGuide({ step, visit }: { step: Step; visit: Visit }) {
  const { lang, t } = useShelf()
  const [fields, setFields] = useState<Partial<Project>>({})
  const project: Project = {
    source: 'toolkit', name: '', idea: '', ...fields,
  }
  const nav = {
    ready: t('Get ready', '使用准备', '準備'),
    project: t('Set up project', '设置工程', 'プロジェクト設定'),
    preview: t('Preview & deliver', '预演和交付', '試写と納品'),
    folders: t('Template folders', '模板目录', 'フォルダー構成'),
  }
  return <main className="start-main">
    <div className="start-mast">
      <div>
        <h1 tabIndex={-1}>{startTitle(lang)}</h1>
        <p>{t(
          'Tell Codex what you want to see. Ask for a 5-second preview you can play in your browser.',
          '告诉 Codex 你想拍什么，请它先做一段能在浏览器里看的 5 秒预演。',
          '撮りたい場面を Codex に伝え、ブラウザで見られる 5 秒の試写を頼みます。')}</p>
        <a className="start-sample" href={'./examples/paper-plane.html#' + lang} {...external}>
          <Play size={15} fill="currentColor" aria-hidden/>{t('Watch the 5-second example', '看 5 秒纸飞机示例', '紙飛行機の作例を見る（5 秒）')}
        </a>
      </div>
      <PaperPlane/>
    </div>
    <nav className="start-steps" aria-label={t('Creation steps', '创作步骤', '制作手順')}>
      {steps.map((id, i) => <a key={id} aria-current={id === step ? 'step' : undefined} href={startHref(lang, id)} onClick={visit}>
        {id === 'folders' ? <FolderTree size={17} aria-hidden/> : <span aria-hidden>{i + 1}</span>}{nav[id]}
      </a>)}
    </nav>
    {step === 'ready' && <Ready visit={visit}/>}
    {step === 'project' && <ProjectStep project={project} change={patch => setFields(prev => ({ ...prev, ...patch }))} visit={visit}/>}
    {step === 'preview' && <Followup/>}
    {step === 'folders' && <TemplateTree download={<DownloadTemplate/>}/>}
    <div className="start-topics" key={step}>
      {startTopics[step].map(id => <Topic key={id} id={id}/>)}
    </div>
  </main>
}
