export type Profile = {address: string, mailbox: string | null, grant_status: string | null, enabled: number, instructions: string}
export type Message = {id: string, sender: string, subject: string, received_at: number, replies: number}
export type Detail = Omit<Message, 'replies'> & {
  body: string, replies: {content: string, destination: string, status: string}[]
}

export function client(token: string) {
  return async function request<T>(path: string, method = "GET", data?: unknown): Promise<T> {
    const response = await fetch("/api/" + path, {
      method,
      headers: {
        ...(token ? { Authorization: "Bearer " + token } : {}),
        ...(data ? {"Content-Type": "application/json"} : {})
      },
      body: data ? JSON.stringify(data) : undefined
    })
    if (response.status === 204) return undefined as T
    const result = await response.json()
    if (!response.ok) {
      throw new Error(typeof result.detail === "string" ? result.detail : "Check your entries and try again.")
    }
    return result
  }
}
