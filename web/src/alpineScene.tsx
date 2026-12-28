import { useLayoutEffect, useRef } from 'react'

type Paint = string | CanvasGradient
type Point = [number, number]

function dice(seed: number) {
  return () => ((seed = Math.imul(seed, 1664525) + 1013904223 | 0) >>> 0) / 4294967296
}

function ease(x: number) {
  x = Math.min(1, Math.max(0, x))
  return x * x * (3 - 2 * x)
}

// Integral of smoothstep. Each change of pace preserves both distance and speed at the cut.
function ramp(x: number, duration: number) {
  if (x <= 0) return 0
  if (x >= duration) return x - duration / 2
  const u = x / duration
  return duration * u * u * u * (1 - u / 2)
}

// Split a ridge into angular rock faces, retaining the authored silhouette at every scale.
function crag(points: Point[], random: () => number, rough = .11) {
  const path = new Path2D()
  function segment(a: Point, b: Point) {
    const [x, y] = a, dx = b[0] - x, dy = b[1] - y
    if (dx * dx + dy * dy < 32) return path.lineTo(...b)
    const n = (random() - .5) * rough * 2
    const mid: Point = [x + dx / 2 + dy * n, y + dy / 2 - dx * n]
    segment(a, mid)
    segment(mid, b)
  }
  path.moveTo(...points[0])
  for (let i = 1; i < points.length; i++) segment(points[i - 1], points[i])
  return path
}

const ridge: Point[] = [
  [-50, 206], [56, 241], [87, 208], [144, 227], [198, 158], [224, 164], [278, 103],
  [311, 120], [343, 116], [420, 188], [450, 179], [505, 208], [578, 150], [607, 139],
  [630, 99], [665, 84], [680, 59], [708, 98], [753, 118], [806, 214], [836, 222],
  [869, 256], [895, 237], [936, 270], [994, 288], [1068, 261], [1110, 224],
  [1148, 235], [1208, 185], [1243, 207], [1292, 142], [1390, 205], [1500, 174],
]
const faces: Point[][] = [
  [[278,103],[237,208],[180,253],[166,291],[263,223],[290,219],[333,185],[345,154]],
  [[342,116],[341,163],[381,246],[366,208],[411,208]],
  [[680,59],[653,144],[625,171],[623,201],[574,228],[502,336],[651,234],[681,172],[674,144],[704,97]],
  [[753,118],[744,153],[762,220],[739,205],[753,252],[705,219],[682,225],[644,308],[783,282],[822,248]],
  [[630,99],[602,154],[526,242],[503,207],[551,174]],
  [[450,179],[497,232],[443,312],[462,249],[421,268]],
  [[1208,185],[1161,234],[1124,317],[1213,241],[1233,211]],
  [[1292,142],[1254,240],[1207,300],[1331,242],[1352,193]],
]

function pine(seed: number) {
  const random = dice(seed)
  const branches = new Path2D('M-1.5 0L0-100L1.5 0Z')
  const tips = new Path2D()
  for (let i = 0; i < 40; i++) {
    const side = i % 2 ? 1 : -1
    const y = -98 + i * 2.12, length = side * (3 + i * .5) * (.42 + random() * .63)
    const drop = 5 + random() * 7
    branches.moveTo(0, y)
    for (let j = 1; j <= 9; j++) {
      branches.lineTo(length * j / 9, y + drop * j / 9 - random() * 3)
    }
    for (let j = 9; j >= 0; j--) {
      branches.lineTo(length * j / 9, y + drop * j / 9 + 1 + random() * 6)
    }
    branches.closePath()
    for (let j = 2; j < 10; j++) {
      const x = length * j / 10, v = y + drop * j / 10 + 1
      branches.moveTo(x,v)
      branches.lineTo(x+side*1.7,v)
      branches.lineTo(x+side*random()*3, v+3+random()*4)
    }
    tips.moveTo(0, y)
    tips.lineTo(length, y + drop)
    tips.lineTo(length * .56, y + drop * .45 - 2)
  }
  // The far shore needs a broken outline, but its needles are subpixel.
  const distant = new Path2D()
  distant.moveTo(0, -100)
  for (const side of [-1, 1]) {
    for (let j=1; j<=18; j++) {
      const level = side < 0 ? j : 19-j
      distant.lineTo(side*level*(.5+random()*.8), level*5-100)
    }
  }
  return { branches, tips, distant }
}

function artwork() {
  const random = dice(712)
  const peaks = crag([...ridge, [1500,420], [-50,420]], random)
  const shadow = faces.map(points => crag(points, random))
  const rock = crag([[-50,220],[70,280],[130,247],[159,263],[245,168],[237,223],[268,213],
    [309,151],[277,241],[354,194],[469,286],[578,194],[548,266],[610,206],[601,244],
    [676,153],[650,216],[723,160],[739,237],[750,214],[786,254],[776,202],[898,306],
    [991,318],[1130,275],[1189,228],[1165,286],[1248,231],[1290,190],[1400,279],
    [1500,251],[1500,426],[-50,426]], random, .18)
  const seams = [new Path2D(), new Path2D(), new Path2D()]
  for (let i = 0; i < 690; i++) {
    const x = random() * 1450, y = 96 + random() * 236, h = 3 + random() ** 2 * 58
    const dx = h * (Math.sin(x / 70 - y / 80) - .5)
    seams[i % 3].addPath(crag([[x,y],[x+dx,y+h],[x+dx*.7-4,y+h*.7]], random))
  }
  const firs = Array.from({ length: 6 }, (_, i) => pine(i * 372 + 8))
  const paper = document.createElement('canvas')
  paper.width = paper.height = 160
  const grain = paper.getContext('2d')!
  const image = grain.createImageData(160, 160)
  for (let i = 0; i < image.data.length; i += 4) {
    image.data.fill(random() < .5 ? 0 : 255, i, i + 3)
    image.data[i + 3] = random() * 18
  }
  grain.putImageData(image, 0, 0)
  return { peaks, rock, shadow, seams, firs, paper }
}

function draw(c: CanvasRenderingContext2D, art: ReturnType<typeof artwork>, time: number) {
  const t = Math.max(0, Math.min(15, time))
  const painted = ease((t - 4.3) / 1.5), dusk = ease((t - 9.8) / 4.5)
  const distance = 68*t + 382*ramp(t-3.7, 2) - 364*ramp(t-10, 3.6) - 86*ramp(t-14, 1)
  const color = (ink: number, day: number, eve: number) => {
    const blend = (n: number) => Math.round(((ink >> n) & 255) * (1-painted)
      + ((day >> n) & 255) * (painted-dusk) + ((eve >> n) & 255) * dusk)
    return 'rgb(' + blend(16) + ',' + blend(8) + ',' + blend(0) + ')'
  }
  function gradient(y: number, end: number, ...colors: string[]) {
    const g = c.createLinearGradient(0, y, 0, end)
    colors.forEach((stop, i) => g.addColorStop(i / (colors.length - 1), stop))
    return g
  }
  function shape(d: string | Path2D, fill: Paint | null, line?: string, width = 1) {
    const path = typeof d === 'string' ? new Path2D(d) : d
    if (fill) { c.fillStyle = fill; c.fill(path) }
    if (line) { c.strokeStyle = line; c.lineWidth = width; c.stroke(path) }
  }
  function rect(x: number, y: number, w: number, h: number, fill: Paint) {
    c.fillStyle = fill
    c.fillRect(x,y,w,h)
  }
  function oval(x: number, y: number, w: number, h: number, fill: Paint) {
    c.beginPath()
    c.ellipse(x, y, w, h, 0, 0, Math.PI * 2)
    c.fillStyle = fill
    c.fill()
  }
  c.lineJoin = c.lineCap = 'round'
  const line = color(0x556575, 0x497288, 0x704c62)
  const sunY = 105 + dusk * 116, sunX = 981 - distance*.009
  const light = color(0xfff9e7,0xfffefa,0xffdd9e)
  rect(0,0,1280,420,gradient(0,370,color(0xeaeae3,0x539ec8,0x625887),
    color(0xf8f4e9,0xb7dfec,0xf99774), color(0xfff3df,0xfff7dc,0xffcf7f)))
  const glow = c.createRadialGradient(sunX,sunY,32,sunX,sunY,267)
  glow.addColorStop(0, '#fff6c795')
  glow.addColorStop(1, '#fff0ae00')
  oval(sunX,sunY,270,270,glow)
  oval(sunX,sunY,40+dusk*9,40+dusk*9,'#fffbdc')
  c.save()
  c.translate(-t*3,0)
  c.globalAlpha = .75
  shape('M-5 99 Q32 92 65 93 Q99 77 135 84 Q164 52 217 72 Q235 66 261 87 L371 91 L147 97Z M738 167 Q780 161 829 160 Q835 148 854 153 Q874 135 903 148 Q939 144 968 158 L1095 165Z M1085 110 Q1132 104 1151 105 Q1173 90 1192 94 Q1250 49 1297 85 L1370 105Z',light)
  shape('M4 111L173 106 M809 176L902 173 M1122 121L1267 115',null,light,3)
  c.restore()
  c.save()
  c.translate(-distance*.03,0)
  shape(art.peaks,gradient(93,360, color(0xfffdf6,0xfffcf0,0xffe4bf),light,color(0xd5dce0,0xa6c5cf,0xd9968b)),line,1.8-painted)
  c.clip(art.peaks)
  for (const face of art.shadow) shape(face,color(0xc0cdd1,0x83acc6,0xb07e97))
  shape(art.rock,gradient(128,377,color(0x7a909f,0x365b79,0x574974),color(0xd5deda,0x9ebec6,0xe5a48f)))
  c.globalAlpha = .44
  shape(art.seams[0],light)
  shape(art.seams[1],line)
  shape(art.seams[2],null,line,1.6-painted)
  if (painted < 1) {
    c.globalAlpha = .57 * (1-painted)
    shape(art.rock, null, line, 1.45)
    for (const face of art.shadow) shape(face, null, line)
    const strokes = dice(324)
    c.clip(art.rock)
    c.beginPath()
    for (let i=0; i<52; i++) {
      const x = strokes()*1490, y = 145+strokes()*154
      for (let j=0; j<10; j++) {
        const u = x+j*4, v = y-j*2+strokes()*6
        c.moveTo(u,v)
        c.lineTo(u-17,v+22*strokes()+9)
      }
    }
    c.stroke()
  }
  c.restore()
  for (let i = 0; i < 5; i++) {
    const x = 367 + t*20 + i*30, y = 87 + Math.sin(i+1)*15 - i*4 + t
    const v = 4*Math.sin(t*3+i*5)
    shape('M'+(x-10)+' '+(y+v)+'q6 -2 10 '+(3-v)+'q5 '+(v-5)+' 11 '+(v-4),null,line,2)
  }
  rect(0,250,1280,175,gradient(250,402,'#fff4d900',color(0xf1efdf,0xd7e7e1,0xffc897)))
  const water = color(0xbccfd0,0x3c949f,0xba716e)
  rect(0,398,1280,160,gradient(398,528,color(0xf6f1df,0xbce4db,0xffc587),water))
  const random = dice(72)
  for (let i=0; i<195; i++) {
    const y = random()*135
    const spark = i%4 === 0
    const x = spark ? sunX+(random()-.5)*(40+y) : random()*1350-30
    c.globalAlpha = (.36+.25*Math.sin(t*3+i*4))*(spark?1:.6)
    rect(x+4*Math.sin(i+t),400+y,random()*48+3,1+y*.012,spark || i%3 ? light : line)
  }
  c.globalAlpha = 1
  function tree(x: number, y: number, h: number, fill: Paint, seed: number) {
    const fir = art.firs[seed % art.firs.length]
    c.save()
    c.translate(x,y)
    c.scale(h*.01,h*.01)
    shape(h < 55 ? fir.distant : fir.branches, fill)
    if (h > 65) {
      c.globalAlpha = .15
      shape(fir.tips, light)
    }
    c.restore()
  }
  function forest(base: number, depth: number, start: number, end: number, height: number, tone: string) {
    c.save()
    c.translate(-distance*depth,0)
    const bank = new Path2D()
    bank.moveTo(start,base)
    const trees = dice(base)
    for (let x=start, i=0; x<end; x+=8,i++) {
      const z = (x-start)/(end-start)
      const y = base - height*Math.pow(depth===.083 ? z : 1-z,1.25)*(1+.15*Math.sin(x*.032)+.05*Math.cos(x*.07))
      bank.lineTo(x,y)
      tree(x,y+6,10+trees()*height*.19,tone,i)
    }
    bank.lineTo(end,base)
    shape(bank,tone)
    rect(start,base,end-start,2,light)
    c.globalAlpha = .22
    c.translate(0,base*2)
    c.scale(1,-1)
    shape(bank,tone)
    c.restore()
  }
  forest(404,.045,-25,913,135,color(0xb6c3c4,0x659a9a,0xad7076))
  forest(420,.083,892,1650,151,color(0x8ca3aa,0x397579,0x78536c))
  forest(453,.106,-20,778,194,color(0x6c858c,0x235c60,0x493f5d))
  const evergreen = color(0x4b666b,0x164549,0x352f4b)
  const deep = color(0x344e55,0x10343c,0x28263f)
  const trees = dice(264)
  for (let i=0; i<46; i++) {
    const x = (i*101 + 4646 - distance*.62)%4646 - 303 + trees()*70
    const height = 35 + trees()**2.9*223
    if (x < -90 || x > 1370) continue
    tree(x,542,height,i%2 ? deep : evergreen,i)
  }
  const road = color(0xc8ccca,0x52616a,0x4f4359)
  const roadEdge = color(0xe5dcc1,0xbaa363,0xd48754)
  shape('M0 498 Q376 550 787 523 T1280 492 V720 H0Z', roadEdge)
  const verge = color(0x849292,0x547346,0x8a5354)
  for (let i=0; i<210; i++) {
    const x = (i*11 + 4620 - distance*.81)%2310 - 310 + random()*17
    const y = 536 - 40*((x-590)/690)**2
    const h = 5 + random()*13
    c.save()
    c.translate(x,y)
    c.scale(1,h/18)
    shape('M-9 7L-22 -9L-10 -3L-14 -18L-5 -8L1 -19L1 -10L12 -16L6 -4L17 -7L9 7Z', i%3 ? verge : roadEdge)
    c.restore()
  }
  shape('M0 517 C372 556 917 555 1280 507V720H0Z',road)
  shape('M0 527 C372 566 917 565 1280 517 M0 667 Q685 679 1280 656',null,light,5)
  for (let i=0; i<7; i++) {
    const x = (i*264 + 3696 - distance*.94)%1848 - 228
    const y = 542 - 33*((x-614)/666)**2
    rect(x,y-61,13,61,light)
    rect(x,y-52,13,17,deep)
    rect(x,y-49,6,10,'#ee7943')
    rect(x+10,y-61,4,61,'#1f303650')
    rect(x-7,y,24,2,'#1f303666')
  }
  for (let i=0; i<135; i++) {
    const x = (random()*1800 + 5400 - distance*1.07)%1800-165
    const y = 562 + random()*127
    rect(x,y,random()*86+8,random()*2+1,i%2 ? '#ffffed2d' : '#13223324')
  }
  for (let i=0; i<6; i++) {
    const x = (i*348 + 4176 - distance*1.09)%2088 - 321
    rect(x,634 - 7*((x-640)/660)**2,179,7,light)
  }
  // Car coordinates are relative to the ground under the midpoint of the axles.
  const carX = 498 + ease((t-3)/6)*63 + dusk*84
  c.save()
  c.translate(carX,608)
  const rubber = '#1b2733', chrome = '#fff1d6'
  oval(-19,0,202,11,'#17253655')
  oval(-3,-1,164,7,'#15222bd0')
  for (const x of [-111,101]) {
    c.save()
    c.translate(x,-32)
    c.rotate((distance+carX)/32)
    oval(0,0,32,32,rubber)
    oval(0,0,25,25,chrome)
    oval(0,0,21,21,'#6e8081')
    for (let i=0; i<7; i++) {
      c.rotate(2*Math.PI/7)
      oval(0,16,3.8,2.6,rubber)
    }
    oval(0,0,12,12,'#bbd0c8')
    oval(0,0,8,8,chrome)
    oval(0,0,4,4,'#cd3f28')
    c.restore()
  }
  c.translate(0,Math.sin(distance/17)*1.1)
  shape('M-161 -28L-169 -49L-164 -83Q-162 -89 -152 -92L-133 -132Q-130 -141 -107 -142L-16 -142Q7 -141 19 -130L63 -92L133 -85Q153 -83 161 -65L167 -32L139 -27C137 -82 62 -81 64 -26H-73C-76 -80 -146 -82 -148 -26Z',
    gradient(-143,-25,'#ff9166','#fb4d2e','#d12e21','#922321'),rubber,3)
  shape('M-135 -127Q-131 -141 -110 -142H-15Q9 -142 22 -127Z',chrome,rubber,2)
  shape('M-146 -93L-127 -128H3Q14 -127 26 -115L51 -91Z',gradient(-128,-90,'#172e3c','#477580'),rubber,3)
  shape('M-121 -126L-146 -94H-122L-99 -126Z M-87 -126L-110 -94H-98L-74 -126Z M-18 -126L-43 -93H-12L9 -125Z', '#b7dcd65c')
  shape('M-86 -130V-90 M-30 -130L-26 -90',null,'#e3432c',9)
  shape('M-86 -126V-92 M-31 -126L-27 -92 M-28 -87V-35H43L49 -90M-86 -89L-79 -61L-69 -35H-28',null,'#7b2321',1.8)
  shape('M-159 -86L69 -86L137 -80M-69 -33H56',null,chrome,3)
  shape('M-145 -55Q-113 -90 -78 -57M70 -55Q101 -88 135 -54',null,'#ff9c70',3)
  for (const x of [-77,-18]) {
    rect(x,-79,18,5,rubber)
    rect(x,-80,17,3,chrome)
  }
  oval(45,-95,11,7,rubber)
  oval(44,-97,9,5,'#fa6a43')
  rect(-168,-74,10,19,'#621c20')
  rect(-168,-73,7,9,'#ffab53')
  rect(-175,-42,23,10,chrome)
  rect(142,-41,33,10,chrome)
  rect(147,-30,18,4,rubber)
  oval(155,-64,10,13,rubber)
  oval(157,-64,8,10,'#ffedbf')
  shape('M-114 -142V-149H3V-142M-124 -149H11',null,rubber,4)
  shape('M-106 -150V-171Q-106 -176 -100 -176H-18Q-12 -176 -12 -170V-150Z','#b76a35',rubber,3)
  rect(-104,-173,90,4,'#eda760')
  rect(-103,-158,89,3,'#75402b')
  for (const x of [-91,-33]) {
    rect(x,-176,7,26,'#5a372b')
    rect(x,-165,7,5,'#f3bc62')
  }
  shape('M-68 -176V-181H-50V-176',null,rubber,3)
  if (dusk > 0) {
    c.globalAlpha = dusk
    const rays = c.createLinearGradient(161,0,534,0)
    rays.addColorStop(0,'#fff496a0')
    rays.addColorStop(1,'#ffe79100')
    shape('M161 -69L536 -70V27L161 -57Z',rays)
    const lamp = c.createRadialGradient(157,-64,6,157,-64,43)
    lamp.addColorStop(0,'#fffed0')
    lamp.addColorStop(1,'#ffbc4000')
    oval(157,-64,44,44,lamp)
    oval(-163,-69,5,6,'#ff7043')
  }
  c.restore()
  shape('M0 684Q601 702 1280 678V720H0Z',evergreen)
  for (let i=0; i<43; i++) {
    const x = (i*61 + 7869 - distance*1.54)%2623 - 500
    tree(x,804,100+random()*53,i%3 ? deep : evergreen,i)
  }
  // A close bough crossing the corners, below the wheels in the centre.
  for (let i=0; i<2; i++) {
    const x = (i*1971 + 7884 - distance*1.74)%3942 - 180
    tree(x,837,170+175*Math.min(1,((x-640)/620)**4),deep,i+1)
  }
  c.globalAlpha = .93 - painted*.35
  c.fillStyle = c.createPattern(art.paper, 'repeat')!
  c.fillRect(0,0,1280,720)
  c.globalAlpha = 1
}

export function AlpineScene({ time }: { time: number }) {
  const canvas = useRef<HTMLCanvasElement>(null)
  const art = useRef<ReturnType<typeof artwork> | null>(null)
  useLayoutEffect(() => {
    const context = canvas.current?.getContext('2d')
    if (!context) return
    art.current ??= artwork()
    draw(context, art.current, time)
  }, [time])
  return <canvas ref={canvas} width={1280} height={720} aria-hidden="true"
    style={{ width: '100%', height: '100%', display: 'block' }}/>
}
