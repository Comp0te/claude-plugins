/** Show a message to the user until they dismiss it. */
export function showToast(message: string): void {
  const toast = document.createElement("div");
  toast.setAttribute("role", "alert");
  toast.textContent = message;
  toast.addEventListener("click", () => toast.remove());
  document.body.append(toast);
}
