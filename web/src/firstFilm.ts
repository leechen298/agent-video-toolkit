import { say } from './labels.ts'
import { routeFromHash, type Filters, type Locale } from './library.ts'
import { startRoute } from './start.ts'

export const homeFilms = [
  { name: 'car', title: { en: 'Mountain drive', zh: '雪山小车', ja: '雪山の車' }, format: '3D', seconds: 4, file: 'highland.jpg' },
  { name: 'plane', title: { en: 'Paper Flight', zh: '屋顶纸飞机', ja: '屋根と紙飛行機' }, format: '2D', seconds: 5, file: 'paper-plane.webp' },
] as const
export type HomeFilm = (typeof homeFilms)[number]

export const demoBase = 'https://leechen298.github.io/agent-video-toolkit/examples/'
export const homeHref = (lang: Locale) => '#/home?lang=' + lang

// Normalize old #start links before rendering so switching aliases keeps playback in place.
export function pageRoute(hash: string, fallback: Locale = 'en') {
  const route = routeFromHash(hash, fallback)
  const guide = startRoute(hash)
  const home = !hash || hash.split('?')[0] === '#/home' || guide?.step === 'create'
  const start = guide?.step === 'create' ? undefined : guide?.step
  return { ...route, lang: guide?.lang ?? route.lang, home, start }
}

export function showHighland(f: Filters) {
  return f.kind === 'recipe' && !f.q && !f.category && !f.type && !f.cost && !f.platform && !f.evidence && !f.verdict
}

// This version starts in an empty folder, without the project wizard or a template.
export function paperPlanePrompt(lang: Locale) {
  const t = say(lang)
  return [
    t('Make a 5-second 2D animation with music. An orange paper plane dips toward a kitten on the eaves, then catches the evening breeze and rises.',
      '请做一段 5 秒的 2D 配乐动画。一架橙色纸飞机俯冲掠过屋檐上的小猫，再乘着晚风飞上天空。',
      '音楽付きの 5 秒の 2D アニメを作ってください。オレンジ色の紙飛行機が軒先の子猫に向かって急降下し、夕風に乗って再び空へ舞い上がります。'),
    t('Draw the tiled rooftops at sunset, just as the lanterns come on. Use warm colors and a fine paper texture.',
      '夕阳下，瓦屋顶连成一片，屋檐的灯笼刚刚亮起。用暖色调的手绘插画风格，保留细腻的纸纹。',
      '夕暮れの瓦屋根が連なり、ちょうちんに明かりがともる景色を、暖色と繊細な紙の質感を生かした手描き風に仕上げてください。'),
    t('Follow the plane with the camera. Let it bank as it turns, with nearby roof tiles moving faster than the distant hills.',
      '镜头跟着纸飞机走，转弯时机翼微微倾斜。近处的瓦片快速向后掠过，远山缓缓移动。',
      'カメラで紙飛行機を追い、旋回するときは翼を少し傾けてください。手前の瓦が遠くの山より速く流れるようにしてください。'),
    t('Write an original instrumental score for soft piano and strings. Let it dip and rise with the plane. Start the music when I press Play and keep it in sync when I pause, seek or replay.',
      '用柔和的钢琴和弦乐创作一段无歌词的原创配乐，随纸飞机俯冲和爬升而起伏。点击播放时响起，暂停、拖动进度和重播时保持音画同步。',
      '柔らかなピアノと弦楽器で、紙飛行機の急降下と上昇に合わせて抑揚のある、歌詞のないオリジナル曲を作ってください。再生ボタンを押すと音楽が始まり、一時停止、再生位置の変更、リプレイでも映像と同期するようにしてください。'),
    t('Draw with Canvas and save the animation and music in one offline file, paper-plane.html, in the current folder. Do not download, install or overwrite anything. Test playback and sync, then give me a link to the file.',
      '用 Canvas 绘制，把动画和配乐一起保存到当前文件夹，可离线打开的单个文件命名为 paper-plane.html。不要联网下载、安装软件或覆盖已有文件。请检查播放和音画同步，再把文件链接发给我。',
      'Canvas で描き、映像と音楽をオフラインで開ける単一のファイル paper-plane.html にまとめ、現在のフォルダーに保存してください。ダウンロード、インストール、上書きはしないでください。再生と音楽の同期を確認して、ファイルへのリンクをください。'),
  ].join('\n\n')
}

// Addresses are fixed public sources. Never put the visitor's path or query string on their clipboard.
export function drivePrompt(lang: Locale, digests: Record<string, string>, offline: boolean) {
  const t = say(lang)
  const files = ['highland.py', 'highland.mp4'].map(file =>
    (offline ? file : demoBase + file) + '  SHA-256 ' + digests[file]).join('\n')
  const command = 'blender -b --factory-startup --python-exit-code 1 -P highland.py -- --out MyDrive'
  return [
    t('Make a 4-second 3D animation. A red camper drives along a road toward snowy mountains. Keep the full original soundtrack, including the English voice, road sounds and lively plucked strings.',
      '请做一段 4 秒的 3D 有声动画。红色小车沿着公路开向雪山，完整保留示例音轨中的英文配音、行车声和轻快的拨弦配乐。',
      '音声付きの 4 秒の 3D アニメを作ってください。赤い車が道路を走って雪山へ向かいます。作例の英語の声、走行音、弦を軽やかに弾く音楽を含む音声トラックをそのまま使ってください。'),
    t('Use the Agent Video Toolkit example. Work only in my new folder outside the toolkit. Check Blender and FFmpeg first. Ask before installing anything. Never overwrite files.',
      '请使用 Agent Video Toolkit 的示例，只在工具库外我新开的文件夹里操作。先检查 Blender 和 FFmpeg，安装前征得我同意，不覆盖已有文件。',
      'Agent Video Toolkit の作例を使ってください。ツール集の外で新しく開いたフォルダーだけで作業し、Blender と FFmpeg を確認してください。インストール前に私に確認し、上書きしないでください。'),
    offline ? t('Use the two files below if present in the working folder. If either is missing, ask me for the location of my local toolkit. Once I provide it, copy only the missing files from its docs/examples/ into the working folder. Stay offline and never overwrite existing files.',
      '先使用工作文件夹中已有的下列文件。如有缺失，请先问我本机工具库的位置。等我提供位置后，只从该工具库的 docs/examples/ 复制缺少的文件到工作文件夹。全程不联网，不覆盖已有文件。',
      '作業フォルダーにある下記のファイルを使ってください。不足があれば、手元のツール集の場所を私に尋ねてください。私が場所を伝えてから、その中の docs/examples/ から不足分だけを作業フォルダーにコピーしてください。ネットに接続せず、既存ファイルは上書きしないでください。')
      : t('Get these two example files from the project website if missing.', '如果缺少以下两个示例文件，请从项目官网取用。', '次の作例ファイルがなければ、プロジェクトのサイトから取得してください。'),
    files,
    t('Verify both hashes and review the script. Stop if a hash differs or the script is unsafe. Run the command in my folder to render new frames and reuse only the audio from the sample.',
      '核对两个文件的摘要并阅读脚本。校验不符或发现不安全操作就停止。按下面的命令重新渲染画面，只从示例视频取声音。',
      '両方のハッシュとスクリプトの内容を確認し、不一致や危険があれば停止してください。次のコマンドで映像を新しく描画し、作例からは音声だけを使います。'),
    command,
    t('Check for 96 frames at 24 fps and 4 seconds of audio. Link MyDrive/highland.mp4 and the editable MyDrive/highland.blend.',
      '检查 24 帧/秒、共 96 帧和 4 秒音频，给我 MyDrive/highland.mp4 和可编辑的 MyDrive/highland.blend 链接。',
      '24 fps で全 96 フレーム、音声 4 秒を確認し、MyDrive/highland.mp4 と編集用の MyDrive/highland.blend へのリンクをください。'),
  ].join('\n\n')
}
