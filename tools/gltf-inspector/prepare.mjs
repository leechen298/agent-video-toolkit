// Offline GLB adaptation. No filesystem callbacks, CDN, network loaders or external buffers.
import fs from "node:fs"
import path from "node:path"
import {createRequire} from "node:module"
import {fileURLToPath} from "node:url"
import {NodeIO} from "@gltf-transform/core"
import {EXTMeshoptCompression, KHRMeshQuantization, KHRTextureBasisu, KHRMaterialsClearcoat, KHRMaterialsSpecular, KHRMaterialsEmissiveStrength, KHRMaterialsTransmission} from "@gltf-transform/extensions"
import {MeshoptDecoder} from "meshoptimizer"
import {BasisUniversal, TranscoderTextureFormat} from "@h00w/basis-universal-transcoder"
import {PNG} from "pngjs"

const {source, target} = JSON.parse(fs.readFileSync(0, "utf8"))
if (source !== fs.realpathSync(source)) throw Error("GLB input changed")
if (!path.isAbsolute(target) || path.dirname(target) !== fs.realpathSync(path.dirname(target))) {
    throw Error("Expected a real output directory")
}
// Basis 2.1 ships a Node Emscripten initializer expecting CommonJS globals even in ESM.
const wasmURL = new URL(import.meta.resolve("@h00w/basis-universal-transcoder/basis_capi_transcoder.wasm"))
let basis
try {
    globalThis.require = createRequire(wasmURL)
    globalThis.__dirname = fileURLToPath(new URL(".", wasmURL))
    basis = await BasisUniversal.getInstance(imports => WebAssembly.instantiate(fs.readFileSync(wasmURL), imports))
} finally {
    delete globalThis.require
    delete globalThis.__dirname
}
await MeshoptDecoder.ready
const io = new NodeIO().registerExtensions([EXTMeshoptCompression, KHRMeshQuantization, KHRTextureBasisu,
    KHRMaterialsClearcoat, KHRMaterialsSpecular, KHRMaterialsEmissiveStrength, KHRMaterialsTransmission])
    .registerDependencies({"meshopt.decoder": MeshoptDecoder})
const document = await io.readBinary(fs.readFileSync(source))
const root = document.getRoot()
const textures = []
for (const texture of root.listTextures()) {
    if (texture.getMimeType() !== "image/ktx2") continue
    const bytes = texture.getImage()
    const header = new DataView(bytes.buffer, bytes.byteOffset, bytes.byteLength)
    if (header.byteLength < 80 || header.getUint32(28, true) || header.getUint32(32, true)
        || header.getUint32(36, true) !== 1) throw Error("KTX2 must be a single 2D image")
    const [w,h] = texture.getSize()
    if (!(w > 0 && h > 0 && w*h <= 16777216)) throw Error("KTX2 size exceeds 16 megapixels")
    const decoder = basis.createKTX2Transcoder()
    try {
        if (!decoder.init(texture.getImage()) || !decoder.startTranscoding()) throw Error("Invalid KTX2")
        const result = decoder.transcodeImageLevel({format: TranscoderTextureFormat.cTFRGBA32, level: 0})
        if (!result || result.width !== w || result.height !== h || result.data.length !== w*h*4) {
            throw Error("Unexpected KTX2 mip dimensions")
        }
        const png = PNG.sync.write({width: w, height: h, data: Buffer.from(result.data)})
        texture.setImage(png).setMimeType("image/png")
        textures.push({name: texture.getName(), width: w, height: h, png_bytes: png.length})
    } finally {
        decoder.dispose()
    }
}

// getElement expands normalized integers into glTF values. Node transforms stay intact.
const converted = new Set()
for (const mesh of root.listMeshes()) for (const primitive of mesh.listPrimitives()) {
    for (const attribute of [primitive, ...primitive.listTargets()]) {
        for (const semantic of attribute.listSemantics()) {
            const accessor = attribute.getAttribute(semantic)
            if (accessor.getComponentType() === 5126 || converted.has(accessor)) continue
            if (!/^(POSITION|NORMAL|TANGENT|TEXCOORD_\d+)$/.test(semantic)) continue
            const n = accessor.getElementSize()
            const values = new Float32Array(accessor.getCount() * n)
            const vector = []
            for (let i=0; i<accessor.getCount(); i++) {
                accessor.getElement(i, vector)
                if (attribute === primitive && (semantic === "NORMAL" || semantic === "TANGENT")) {
                    const length = Math.hypot(vector[0], vector[1], vector[2])
                    if (!length) throw Error("Zero-length normal or tangent")
                    for (let k=0; k<3; k++) vector[k] /= length
                }
                values.set(vector, i*n)
            }
            accessor.setArray(values).setNormalized(false)
            converted.add(accessor)
        }
    }
}
const compression = new Set(["EXT_meshopt_compression","KHR_mesh_quantization","KHR_texture_basisu"])
for (const ext of root.listExtensionsUsed()) {
    if (compression.has(ext.extensionName)) ext.dispose()
}
const glb = await io.writeBinary(document)
fs.writeFileSync(target, glb, {flag:"wx"})
console.log(JSON.stringify({
    meshes: root.listMeshes().length, nodes: root.listNodes().length, materials: root.listMaterials().length,
    textures, unpacked_accessors: converted.size, bytes: glb.length
}))
