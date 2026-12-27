#!/usr/bin/env bash
set -eu
mkdir -p src/drafts src/forms src/server src/sync
cat > package.json <<'SCAFFOLD_EOF'
{
  "name": "field-forms",
  "private": true,
  "type": "module",
  "scripts": { "test": "node --test" }
}
SCAFFOLD_EOF

cat > README.md <<'SCAFFOLD_EOF'
# field-forms

Inspectors fill in forms on a tablet, often offline. Two inspectors can work on the same form.
SCAFFOLD_EOF

cat > src/sync/push.js <<'SCAFFOLD_EOF'
import { drafts } from '../drafts/store.js'

export async function pushDrafts() {
  for (const draft of drafts.all()) {
    await fetch(`/forms/${draft.formId}`, { method: 'PUT', body: JSON.stringify(draft.fields) })
    drafts.remove(draft.formId)
  }
}
SCAFFOLD_EOF

cat > src/sync/pull.js <<'SCAFFOLD_EOF'
import { forms } from '../forms/store.js'

export async function pullForms() {
  const list = await (await fetch('/forms')).json()
  for (const form of list) forms.set(form.id, form)
}
SCAFFOLD_EOF

cat > src/drafts/store.js <<'SCAFFOLD_EOF'
const rows = new Map()

export const drafts = {
  all: () => [...rows.values()],
  put: (formId, fields) => rows.set(formId, { formId, fields }),
  remove: (formId) => rows.delete(formId),
}
SCAFFOLD_EOF

cat > src/forms/store.js <<'SCAFFOLD_EOF'
const rows = new Map()

export const forms = {
  get: (id) => rows.get(id),
  set: (id, form) => rows.set(id, form),
}
SCAFFOLD_EOF

cat > src/server/forms.js <<'SCAFFOLD_EOF'
const db = new Map()

export function putForm(id, fields) {
  db.set(id, { id, ...fields })
}
SCAFFOLD_EOF

git init -q
git add -A
git -c user.name=dev -c user.email=dev@example.com -c commit.gpgsign=false commit -qm "Initial import"
