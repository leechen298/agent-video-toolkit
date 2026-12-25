// The Python preflight sends exact, local resource names. Never resolve a remote URI.
import fs from "node:fs"
import path from "node:path"
import validator from "gltf-validator"

const {source, dependencies, extensions} = JSON.parse(fs.readFileSync(0, "utf8"))
const allowed = new Set(dependencies)
const local = (file) => {
    if (file !== fs.realpathSync(file) || !fs.statSync(file).isFile()) throw Error("Path changed")
    // The validator can address the backing ArrayBuffer from byte zero. A pooled
    // Node Buffer can be a small slice of a much larger allocation.
    const data = fs.readFileSync(file)
    return data.byteOffset === 0 && data.buffer.byteLength === data.byteLength
        ? data : Uint8Array.from(data)
}
const {issues} = await validator.validateBytes(local(source), {
    uri: path.basename(source),
    format: path.extname(source).slice(1).toLowerCase(),
    maxIssues: 400,
    externalResourceFunction: async (uri) => {
        const key = decodeURIComponent(uri)
        if (!allowed.has(key) || key.startsWith("/") || key.includes("\\") || key.includes(":")
            || key.split("/").includes("..")) throw Error("External URI not approved")
        return local(path.join(path.dirname(source), key))
    }
})
const unsupported = extensions.filter(name => !validator.supportedExtensions().includes(name))
const messages = issues.messages.sort((a,b) => a.severity - b.severity)
const unknown = messages.some(i => i.code === "UNSUPPORTED_EXTENSION")
const trim = ({code, message, severity, pointer}) => ({
    code, message: message.slice(0, 220), severity, pointer: pointer?.slice(0, 160)
})
console.log(JSON.stringify({
    ok: !issues.numErrors && !issues.truncated && !unsupported.length && !unknown,
    validator: validator.version(), errors: issues.numErrors, warnings: issues.numWarnings,
    issues: messages.slice(0, 12).map(trim), unsupported, truncated: Boolean(issues.truncated)
}))
