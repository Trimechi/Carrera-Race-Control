// Builds build/icon.ico from build/icon.png (256x256), without dependencies.
// The drawing is frontend/public/icon.svg. After changing it, export it as build/icon.png
// (256x256) and build/icon-512.png (512x512, macOS and Linux), then run this script.
import { readFileSync, writeFileSync } from 'node:fs'
import { join } from 'node:path'
import { desktopDir } from './lib.mjs'

const png = readFileSync(join(desktopDir, 'build', 'icon.png'))
if (png.readUInt32BE(16) !== 256 || png.readUInt32BE(20) !== 256) {
  throw new Error('build/icon.png must be 256x256')
}
// ICO with one PNG-compressed 256x256 image
const header = Buffer.alloc(22)
header.writeUInt16LE(1, 2)
header.writeUInt16LE(1, 4)
header.writeUInt16LE(1, 10) // bytes 6 and 7 stay 0: 0 means 256
header.writeUInt16LE(32, 12)
header.writeUInt32LE(png.length, 14)
header.writeUInt32LE(22, 18)
writeFileSync(join(desktopDir, 'build', 'icon.ico'), Buffer.concat([header, png]))
console.log('wrote build/icon.ico')
