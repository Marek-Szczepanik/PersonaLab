/** Zkrátí název modelu z Hugging Face na čitelnou podobu; běžné názvy z Ollamy ponechá. */
export function displayModelName(model: string): string {
  if (!model.startsWith('hf.co/')) return model
  const name = model.split('/').pop() ?? model
  return name.replace(/:[^:]+$/, '').replace(/-GGUF$/i, '')
}
