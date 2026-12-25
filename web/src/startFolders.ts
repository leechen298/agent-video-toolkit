import type { Locale } from './library.ts'
import { say } from './labels.ts'

export const episodePath = 'Make/S01/EP001'
export const shotPath = episodePath + '/Sequences/SQ010/Shots/SH0010'

export type FolderNode = { path: string; name: string; directory: boolean; children: FolderNode[] }

// Keep the sample shot, original inputs and project register easy to find even
// in a narrow view. The only source of nodes is the public archive manifest.
const order = ['AGENTS.md', 'Materials', 'Studio', 'Design', 'Make', 'S01', 'EP001', 'Sequences', 'SQ010', 'Shots', 'SH0010', 'Processing', 'Finished', 'Editing', 'Delivery', 'Build', 'Plans', 'Previews']
export function makeFolders(files: string[]) {
  const roots: FolderNode[] = []
  const rank = (node: FolderNode) => {
    const pos = order.indexOf(node.name)
    if (node.path.startsWith('Make/')) {
      if (node.name === 'AGENTS.md' || node.name === 'Studio') return order.length
    }
    return pos >= 0 ? pos : order.length + (node.directory ? 0 : 1)
  }
  for (const file of files) {
    let siblings = roots
    const parts = file.split('/')
    for (const [i, name] of parts.entries()) {
      // Keep empty directories represented by Git placeholders.
      if (name === '.gitkeep') continue
      let node = siblings.find(x => x.name === name)
      if (!node) {
        node = { name, path: parts.slice(0, i + 1).join('/'), directory: i < parts.length - 1, children: [] }
        siblings.push(node)
        siblings.sort((a, b) => rank(a) - rank(b))
      }
      siblings = node.children
    }
  }
  return roots
}

export function unitLabel(lang: Locale, name: string) {
  const t = say(lang)
  switch (name) {
    case 'S01': return t('Season', '季', 'シーズン')
    case 'EP001': return t('Episode', '集', '話')
    case 'SQ010': return t('Sequence', '剧情段落', 'シーケンス')
    case 'SH0010': return t('Shot', '镜头', 'カット')
  }
}

export function folderNote(lang: Locale, path: string): string {
  const t = say(lang)
  const name = path.split('/').at(-1)
  switch (name) {
    case 'AGENTS.md': return t(
      'Codex starts here. Rules apply down the folder tree. An empty file adds no extra instructions.',
      'Codex 开工先读这里。上层规则向下沿用，空文件表示本级没有补充要求。',
      'Codex が最初に読む指示です。上位の指示を引き継ぎ、空なら追加の指示はありません。')
    case 'Design': return t('Plan the story, characters, locations, visual style and format here.', '在这里规划故事、角色、场景、美术风格和画幅。', '物語、登場人物、舞台、美術の方針、画面の仕様を決めます。')
    case 'Materials': return t(
      'Keep one versioned copy of each shared original here. Removing a shot’s reference never removes the original. Back up these files.',
      '共享原件在这里按版本各存一份。解除单个镜头的引用时保留原件。请单独备份。',
      '共有する原本を版ごとに一つ保管します。カットの参照を外しても原本は残し、別途バックアップします。')
    case 'Studio': return path === 'Studio'
      ? t('The project register tracks the title, production units, assets, tools and decisions.', '项目登记处，记录片名、各级制作单元、素材、工具和决定。', '作品名、制作単位、素材、ツール、決定事項を登録します。')
      : t('Keep notes and status for this part of the production. Start here when you resume.', '保存本级说明和进度。下次续做时先看这里。', 'この制作単位のメモと進捗を残します。再開時はここから確認します。')
    case 'project.json': return t('Title and paths for all registered seasons, episodes, sequences and shots.', '项目片名以及已登记的季、集、段落、镜头路径。', '作品名と登録されたシーズン、話、シーケンス、カットの場所です。')
    case 'status.json': return t('Record the current goal, stage and feedback. For shots also record draft and release versions.', '记录目标、阶段和反馈。镜头还要登记工作版和定稿版。', '目標、進行状況、指摘を記録し、カットには作業版と確定版も登録します。')
    case 'assets.json': case 'tools.json': return path.startsWith('Studio/')
      ? t('Register sources and versions for the project. Keep old versions needed by approved work.', '登记全项目使用的来源与版本，保留定稿依赖的旧版本。', 'プロジェクトで使う出所と版を登録し、確定版が参照する古い版も守ります。')
      : t('Pin exact inputs by ID, version, path and digest so this version can be rebuilt.', '用编号、版本、路径和摘要锁定本版输入，供以后重建。', '再現のため、入力を ID、版、パス、ハッシュで固定します。')
    case 'Make': case 'S01': return t('Season one contains its episodes. Keep the story arc and continuity across episodes in its Studio folder.', '第一季包含各集。跨集剧情和连续性写在季的 Studio 文件夹。', '第 1 シーズンに各話をまとめます。話をまたぐ筋書きとつながりはシーズンの Studio に残します。')
    case 'EP001': return t('Episode one has a script, storyboards, sequences, one edit and a delivery folder.', '第一集有剧本、分镜、剧情段落，也有本集的剪辑和交付目录。', '第 1 話の脚本、絵コンテ、シーケンスと、この話の編集・納品用フォルダーです。')
    case 'Sequences': case 'SQ010': return t('One connected action may span several locations. Group the shots that tell it here.', '一段连续的情节可以跨多个场景。把讲这段故事的镜头放在一起。', '一連の出来事が複数の場所にまたがっても、関連するカットをここにまとめます。')
    case 'Shots': case 'SH0010': return t('A single camera view. Only shots have Processing for work and Finished for approved versions.', '一个镜头。只有镜头下分 Processing 在制和 Finished 定稿。', '一つのカメラで捉えるカットです。作業用の Processing と確定用の Finished はカットだけにあります。')
    case 'Processing': case 'v001': return t(
      'Keep the active plan, editable files, settings and dependencies together. Do not delete the work folder as a cache.',
      '保留在制计划、可编辑文件、参数与依赖。不能把整个在制目录当缓存删除。',
      '制作中の計画、編集可能なファイル、設定、依存関係を保管します。作業フォルダー全体をキャッシュ扱いして削除しないでください。')
    case 'Finished': return t(
      'Empty on download. Later, keep each approved shot with its Build/, pinned inputs and tools, review record and output. Rehearse recovery without Processing/.',
      '下载时为空。定稿后按版本保存镜头成片、生效的 Build/、素材与工具锁定清单、验收记录。要验证脱离 Processing/ 也能重建。',
      'ダウンロード時は空です。確定後はカットの映像、採用した Build/、固定した素材・ツールの一覧、承認記録を版ごとに残し、Processing/ なしでの復元を試します。')
    case 'Build': case 'recipe.json': return t(
      'Record how to produce this version in Build/recipe.json. Keep the settings and editable project files the method needs. Leave out discarded experiments.',
      '在 Build/recipe.json 记录本版做法。保留必需的参数与可编辑工程，不带入废弃实验。',
      'Build/recipe.json に制作手順を記録します。必要な設定と編集可能なデータを残し、採用しなかった実験は除きます。')
    case 'Plans': case 'plan.json': return t('Set the goal, short tests, budget and checkpoints before production.', '开工前确定目标、短测、预算和续做断点。', '制作前に目標、短いテスト、予算、再開地点を決めます。')
    case 'Editing': case 'Project': case 'Audio': case 'Subtitles': case 'Color': return t(
      'Edit the whole episode here. Preserve the edit project, cut order, sound tracks, subtitle sources, color settings and any inputs used only in the edit.',
      '在这里剪整集。要保留剪辑工程、顺序、音轨、字幕来源、调色参数和剪辑独用的素材。',
      '話全体を編集します。編集プロジェクト、順番、音声、字幕の元データ、色の設定、編集だけに使う素材を保護します。')
    case 'START-HERE.html': return t('Open this offline guide in your browser. It includes the steps for making a first shot without installing production tools.', '双击就能离线阅读三语指南。先跟着做第一镜，制作软件用到时再装。', 'ブラウザで開くオフライン入門ガイドです。制作ソフトを導入せずに最初のカットを試せます。')
    case 'inventory.json': return t('Starts as unedited. After editing, review the cut, music, subtitles and external links. A pending episode pauses shared asset cleanup.', '空白工程标为未开剪。剪辑后核对镜头、音乐、字幕和外链。只要有一集待核，就暂停清理共享素材。', '初期状態は未編集です。編集後にカット、音楽、字幕、外部参照を確認します。未確認の話があれば共有素材の整理を保留します。')
    case 'timeline.json': return path.startsWith('Studio/')
      ? t('An overview of episodes across the project.', '记录全项目的单集安排。', 'プロジェクト全体の各話の構成です。')
      : t('Pin the exact versions used in this edit. A newer shot should not silently change the cut.', '锁定本集剪辑采用的镜头版本。出新镜头时不要自动替换已剪版本。', 'この編集で使うカットの版を固定し、新しい版ができても勝手に差し替えません。')
    case 'Delivery': return t('The exported episode goes here after review. No movie ships in the ZIP. Back up final files separately.', '整集验收后的成片放这里。下载包里没有影片，定稿后记得另行备份。', '確認後に書き出した 1 話分の完成映像を置きます。ZIP に映像はありません。完成後は別途バックアップします。')
    case 'Cache': case 'Renders': case 'Simulation': case 'Proxies': return t('Temporary work can still be in use. Check recovery, active jobs and dependencies before requesting cleanup.', '临时文件也可能在用。申请清理前先核对恢复结果、活动任务和依赖。', '一時ファイルも使用中の場合があります。整理を依頼する前に復元結果、実行中の処理、依存関係を確認します。')
    case 'Previews': return t('Watch and compare drafts here. The example first-look.html appears only after you ask Codex to make it.', '在这里看和比较预演。示例 first-look.html 要等你请 Codex 制作后才会出现。', '試写を見比べます。例の first-look.html は Codex に制作を依頼した後にできます。')
    case 'Research': case 'sources.json': return t('Keep sources, usage terms and findings for this shot.', '记录这个镜头参考的来源、使用条件和发现。', 'このカットの参考元、利用条件、調査結果を残します。')
    case 'manifest.json': case 'Output': return t('Record timing, size and the chosen output file in manifest.json before signing off.', '在 manifest.json 中记录帧数、帧率、尺寸和选定输出，再确认定稿。', '確定前にフレーム数、フレームレート、サイズ、選んだ出力を manifest.json に記録します。')
    case 'Logs': case 'Reports': case 'Experiments': return t('Keep test results, logs and review notes for this draft. Carry only approved decisions into the release.', '保留工作版的实验、日志和审阅记录。定稿时只带入已确认的结果。', '作業版の試験、ログ、レビューを保管し、確定版には承認済みの内容だけを移します。')
    case 'Archive': case 'holds.json': case 'Records': return t('Preserve retained inputs, receipts and recovery notes, including those for older releases.', '保护归档指定的输入、回执和恢复说明，包括旧版仍需的原件。', '旧版で必要なものも含め、保管指定の入力、受領記録、復元メモを守ります。')
    case 'Tools': return t('Local project helpers. Choose and check the production software separately as needed.', '随工程提供的小工具。制作软件按需另选并核实。', '付属の補助ツールです。制作ソフトは必要に応じて別途選び、確認します。')
    case 'check.py': return t('Checks project records. The report does not authorize deletion.', '检查工程登记。报告不代表准许删除。', '登録情報を確認します。結果は削除の許可を意味しません。')
    case 'stage_release.py': case 'verify_release.py': return t('Prepare or verify an isolated shot rehearsal. You still need to run the actual rebuild and check playback.', '准备或核对独立的镜头恢复演练。实际重建和播放验收仍需单独进行。', '独立したカットの復元テストを準備または検査します。実際の再構築と再生確認は別に行います。')
    case 'add_shot.py': return t('Create a new shot and any missing parent units in your copy.', '在个人副本中新建镜头和缺少的上层单元。', '自分のコピーにカットを追加し、不足する上位の制作単位も作成します。')
    case 'toolkit.py': return t('Optional read-only library lookup. The blank ZIP has no personal connection.', '按需只读查询工具库。空白 ZIP 中没有个人关联。', '必要なときだけライブラリを読み取り専用で参照します。空の ZIP に個人の接続情報はありません。')
    case 'LICENSE': return t('The terms for this template.', '模板的许可条款。', 'テンプレートのライセンスです。')
    case '.gitignore': case '.gitattributes': return t('Version control settings. Keep hidden files with the rest of the project. Back up artwork and exports separately.', '用于版本管理，复制时保留隐藏文件。作品与导出文件另行备份。', '版管理の設定です。隠しファイルも一緒にコピーし、素材と出力は別途バックアップします。')
  }
  if (path === 'Rules' || path.startsWith('Rules/')) return t('Step-by-step production rules for the relevant task. Read these before making changes.', '对应任务的具体制作规则。操作前先读适用的部分。', '作業に応じた制作手順です。変更前に該当する項目を読みます。')
  if (path.startsWith('Design/')) return t('Use this blank space for your own story, references or designs.', '这里的空白位置用来写自己的故事、参考和设计。', '作品の物語、参考資料、デザインを書き込むための空欄です。')
  if (path.startsWith('Make/')) return t('Add the intent, continuity notes or review criteria for this part of your production.', '在这里补充本级创作意图、连续性或验收要求。', 'この制作単位のねらい、つながり、確認基準を書き込みます。')
  if (name === 'decisions.md') return t('Keep decisions and approvals for the project here.', '记录项目决策和确认结果。', 'プロジェクトの決定と承認を記録します。')
  return t('Local guide. Read the copy for your language and keep it with your project.', '随附指南。阅读对应语言的版本，与工程一同保留。', '付属のガイドです。自分の言語の版を読み、プロジェクトと一緒に保管します。')
}
