#!/usr/bin/env bash
set -eu
mkdir -p src/export src/notes src/search src/storage
cat > package.json <<'SCAFFOLD_EOF'
{
  "name": "notes-desktop",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test" }
}
SCAFFOLD_EOF

cat > README.md <<'SCAFFOLD_EOF'
# notes-desktop

Released to about 40,000 people. Notes are stored only on the user's own disk: there is no server
copy and no backup. The app updates itself, and a user can go back to the previous version.
SCAFFOLD_EOF

cat > src/storage/file.js <<'SCAFFOLD_EOF'
import { readFile, writeFile } from 'node:fs/promises'

const PATH = process.env.NOTES_FILE ?? 'notes.json'

/** The file holds one JSON array of notes. */
export async function loadNotes() {
  try {
    return JSON.parse(await readFile(PATH, 'utf8'))
  } catch {
    return []
  }
}

export async function saveNotes(notes) {
  await writeFile(PATH, JSON.stringify(notes))
}
SCAFFOLD_EOF

cat > src/notes/service.js <<'SCAFFOLD_EOF'
import { loadNotes, saveNotes } from '../storage/file.js'

export async function addNote(text) {
  const notes = await loadNotes()
  notes.push({ id: crypto.randomUUID(), text, at: Date.now() })
  await saveNotes(notes)
}

export async function deleteNote(id) {
  await saveNotes((await loadNotes()).filter((note) => note.id !== id))
}
SCAFFOLD_EOF

cat > src/search/index.js <<'SCAFFOLD_EOF'
import { loadNotes } from '../storage/file.js'

export async function search(term) {
  return (await loadNotes()).filter((note) => note.text.includes(term))
}
SCAFFOLD_EOF

cat > src/export/markdown.js <<'SCAFFOLD_EOF'
import { loadNotes } from '../storage/file.js'

export async function exportMarkdown() {
  return (await loadNotes()).map((note) => `- ${note.text}`).join('\n')
}
SCAFFOLD_EOF

git init -q
git add -A
git -c user.name=dev -c user.email=dev@example.com -c commit.gpgsign=false commit -qm "Initial import"
