import ReactMarkdown, { type Components } from "react-markdown";

// Answers can be steered by text inside uploaded documents. A remote image
// would be fetched as soon as it renders and could carry conversation content
// in its URL, so images are shown as their alt text and never loaded.
const components: Components = {
  img: ({ alt }) => <span className="italic text-slate-400">[image: {alt || "untitled"}]</span>,
  a: ({ href, title, children }) => (
    <a href={href} title={title || href} target="_blank" rel="noopener noreferrer nofollow">
      {children}
    </a>
  ),
};

export function SafeMarkdown({ children }: { children: string }) {
  return <ReactMarkdown components={components}>{children}</ReactMarkdown>;
}
