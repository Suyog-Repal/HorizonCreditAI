import Markdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

const allowedElements = [
  'p', 'br', 'strong', 'em', 'ul', 'ol', 'li', 'h1', 'h2', 'h3',
  'blockquote', 'code', 'pre', 'table', 'thead', 'tbody', 'tr', 'th', 'td', 'a',
]

export default function MarkdownMessage({ content }: { content: string }) {
  return (
    <div className="chat-markdown text-sm leading-7 text-ink break-words">
      <Markdown
        remarkPlugins={[remarkGfm]}
        skipHtml
        allowedElements={allowedElements}
        components={{
          h1: ({ children }) => <h3 className="font-display text-lg font-extrabold mt-5 mb-2 first:mt-0">{children}</h3>,
          h2: ({ children }) => <h3 className="font-display text-base font-extrabold mt-5 mb-2 first:mt-0">{children}</h3>,
          h3: ({ children }) => <h3 className="font-display font-bold mt-4 mb-1 first:mt-0">{children}</h3>,
          p: ({ children }) => <p className="my-3 first:mt-0 last:mb-0">{children}</p>,
          ul: ({ children }) => <ul className="list-disc pl-5 my-3 space-y-1">{children}</ul>,
          ol: ({ children }) => <ol className="list-decimal pl-5 my-3 space-y-1">{children}</ol>,
          li: ({ children }) => <li className="pl-1">{children}</li>,
          strong: ({ children }) => <strong className="font-bold text-ink">{children}</strong>,
          blockquote: ({ children }) => <blockquote className="border-l-2 border-teal pl-4 my-4 text-slate-600">{children}</blockquote>,
          a: ({ href, children }) => <a href={href} target="_blank" rel="noopener noreferrer" className="text-teal underline underline-offset-2">{children}</a>,
          pre: ({ children }) => <pre className="overflow-x-auto rounded-lg bg-white border border-line p-3 my-3 text-xs leading-5">{children}</pre>,
          code: ({ children }) => <code className="rounded bg-white px-1 py-0.5 text-xs">{children}</code>,
          table: ({ children }) => <table className="w-full text-left my-3 text-xs">{children}</table>,
        }}
      >{content}</Markdown>
    </div>
  )
}
