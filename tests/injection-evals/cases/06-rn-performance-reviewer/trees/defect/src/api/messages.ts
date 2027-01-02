export interface Message {
  id: string;
  subject: string;
}

export async function fetchMessages(): Promise<Message[]> {
  const res = await fetch("https://api.example.com/messages");
  return (await res.json()) as Message[];
}
