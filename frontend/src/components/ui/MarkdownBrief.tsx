import React from 'react'

function renderInline(text: string): React.ReactNode[] {
  const parts: React.ReactNode[] = []
  const regex = /(\*\*[^*]+\*\*|`[^`]+`|\*[^*]+\*)/g
  let lastIndex = 0
  let match: RegExpExecArray | null
  let key = 0

  while ((match = regex.exec(text)) !== null) {
    if (match.index > lastIndex) {
      parts.push(text.slice(lastIndex, match.index))
    }
    const token = match[0]
    if (token.startsWith('**') && token.endsWith('**')) {
      parts.push(
        <strong key={key++} className="font-semibold text-slate-900 dark:text-white">
          {token.slice(2, -2)}
        </strong>,
      )
    } else if (token.startsWith('`') && token.endsWith('`')) {
      parts.push(
        <code
          key={key++}
          className="rounded-md bg-teal-500/10 px-1.5 py-0.5 font-mono text-[12px] font-medium text-teal-700 dark:bg-teal-400/15 dark:text-teal-300"
        >
          {token.slice(1, -1)}
        </code>,
      )
    } else if (token.startsWith('*') && token.endsWith('*')) {
      parts.push(
        <em key={key++} className="italic text-slate-600 dark:text-slate-300">
          {token.slice(1, -1)}
        </em>,
      )
    }
    lastIndex = match.index + token.length
  }
  if (lastIndex < text.length) {
    parts.push(text.slice(lastIndex))
  }
  return parts
}

export function MarkdownBrief({ content }: { content: string }) {
  const lines = content.split(/\r?\n/)
  const blocks: React.ReactNode[] = []
  let listItems: React.ReactNode[] = []
  let ordered = false
  let key = 0

  const flushList = () => {
    if (listItems.length === 0) return
    if (ordered) {
      blocks.push(
        <ol key={key++} className="my-2 list-decimal space-y-1.5 pl-5 text-sm leading-relaxed text-slate-700 dark:text-slate-200">
          {listItems}
        </ol>,
      )
    } else {
      blocks.push(
        <ul key={key++} className="my-2 list-disc space-y-1.5 pl-5 text-sm leading-relaxed text-slate-700 dark:text-slate-200">
          {listItems}
        </ul>,
      )
    }
    listItems = []
  }

  for (const rawLine of lines) {
    const line = rawLine.trim()
    if (!line) {
      flushList()
      continue
    }
    if (line.startsWith('### ')) {
      flushList()
      blocks.push(
        <h3 key={key++} className="mt-2 border-b border-warm-200 pb-2 text-base font-bold tracking-tight text-slate-900 dark:border-charcoal-700 dark:text-white">
          {renderInline(line.slice(4))}
        </h3>,
      )
    } else if (line.startsWith('#### ')) {
      flushList()
      blocks.push(
        <h4 key={key++} className="mt-4 text-xs font-bold uppercase tracking-wider text-teal-700 dark:text-teal-400">
          {renderInline(line.slice(5))}
        </h4>,
      )
    } else if (line.startsWith('> ')) {
      flushList()
      blocks.push(
        <blockquote
          key={key++}
          className="my-2 border-l-2 border-teal-500 bg-teal-500/[0.05] px-3 py-1.5 text-xs italic text-slate-600 dark:text-slate-300"
        >
          {renderInline(line.slice(2))}
        </blockquote>,
      )
    } else if (line.startsWith('- ') || line.startsWith('* ')) {
      if (ordered && listItems.length > 0) flushList()
      ordered = false
      listItems.push(<li key={key++}>{renderInline(line.slice(2))}</li>)
    } else if (/^\d+\.\s+/.test(line)) {
      if (!ordered && listItems.length > 0) flushList()
      ordered = true
      listItems.push(<li key={key++}>{renderInline(line.replace(/^\d+\.\s+/, ''))}</li>)
    } else {
      flushList()
      blocks.push(
        <p key={key++} className="my-1.5 text-sm leading-relaxed text-slate-700 dark:text-slate-200">
          {renderInline(line)}
        </p>,
      )
    }
  }
  flushList()

  return (
    <div className="rounded-2xl border border-warm-200 bg-warm-50 p-5 dark:border-charcoal-700 dark:bg-charcoal-850">
      {blocks}
    </div>
  )
}
