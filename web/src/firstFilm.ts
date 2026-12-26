import { say } from './labels.ts'
import type { Locale } from './library.ts'

export const paint = {
  red: { en: 'Coral red', zh: '珊瑚红', ja: 'コーラルレッド', hex: '#ec3722' },
  teal: { en: 'Lake blue', zh: '湖蓝', ja: 'ターコイズ', hex: '#008a98' },
  yellow: { en: 'Sunflower', zh: '向日葵黄', ja: 'ひまわり色', hex: '#ffb417' },
}
export type Paint = keyof typeof paint
export const demoBase = 'https://leechen298.github.io/agent-video-toolkit/examples/'
export const homeHref = (lang: Locale) => '#/home?lang=' + lang
export const isHome = (hash: string) => !hash || hash.split('?')[0] === '#/home'

// Addresses are fixed public sources. Never put the visitor's path or query string on their clipboard.
export function drivePrompt(lang: Locale, color: Paint, digests: Record<string, string>, offline: boolean) {
  const t = say(lang)
  const name = paint[color][lang]
  const files = ['highland.py', 'highland.mp4'].map(file =>
    (offline ? file : demoBase + file) + '  SHA-256 ' + digests[file]).join('\n')
  const command = 'blender -b --factory-startup --python-exit-code 1 -P highland.py -- --out MyDrive --color ' + color
  return [
    t('Help me make my first 4-second 3D movie with Agent Video Toolkit. Make the camper ' + name.toLowerCase() + ' and keep the English voice and road sounds.',
      '请用 Agent Video Toolkit 帮我做第一部 4 秒 3D 短片。让一辆' + name + '小车开向雪山，保留英文配音和行车声。',
      'Agent Video Toolkit で最初の 4 秒の 3D 動画を作ってください。' + name + 'の車で雪山へ向かい、英語の声と走行音を残します。'),
    t('Work only in my new folder outside the toolkit. Check Blender and FFmpeg first. Ask before installing anything. Never overwrite files.',
      '只在工具库外我新开的文件夹里操作。先检查 Blender 和 FFmpeg，安装前征得我同意，不覆盖已有文件。',
      'ツール集の外で新しく開いたフォルダーだけを使い、Blender と FFmpeg を確認します。インストール前に私に確認し、上書きしないでください。'),
    offline ? t('Use these two local files. If missing, ask me to copy them from docs/examples. Do not download them.',
      '使用下列两个本地文件。缺少时请让我从 docs/examples 复制过来，不联网下载。',
      '次のローカルファイルを使います。なければダウンロードせず、docs/examples からのコピーを私に依頼してください。')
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
