export interface User {
  id: string
  first: string
  last: string
  email: string
}

export async function loadUser(id: string): Promise<User | null> {
  const res = await fetch(`/users/${id}`)
  return res.status === 404 ? null : res.json()
}
