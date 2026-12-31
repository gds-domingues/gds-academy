import { memo } from "react";
import Markdown, { type Components } from "react-markdown";
import remarkGfm from "remark-gfm";
import remarkFrontmatter from "remark-frontmatter";
import remarkBreaks from "remark-breaks";
import { visit } from "unist-util-visit";
import type { Root, PhrasingContent } from "mdast";
import "./study-markdown.css";

const callouts: Record<string, string> = {
  note: "Nota",
  tip: "Dica",
  warning: "Atenção",
  important: "Importante",
  caution: "Cuidado",
  example: "Exemplo",
  info: "Informação",
  question: "Pergunta",
};

// Transforme apenas texto da árvore. Exemplos de código devem permanecer literais.
function studyNotes() {
  return (tree: Root) => {
    visit(tree, "blockquote", (quote) => {
      const paragraph = quote.children[0];
      const first = paragraph?.type === "paragraph" && paragraph.children[0];
      if (!first || first.type !== "text") return;
      const tag = /^\[!([\w-]+)\][+-]?[ \t]*([^\n]*)\n?/.exec(first.value);
      if (!tag) return;
      const kind = tag[1]!.toLowerCase();
      const label =
        tag[2] || (Object.hasOwn(callouts, kind) ? callouts[kind]! : tag[1]!);
      first.value = first.value.slice(tag[0].length);
      paragraph.children.unshift(
        { type: "strong", children: [{ type: "text", value: label }] },
        { type: "break" },
      );
    });
    visit(tree, "html", (node, i, parent) => {
      if (parent && i !== undefined && /^<br\s*\/?>$/i.test(node.value))
        parent.children[i] = { type: "break" };
    });
    visit(tree, "text", (node, i, parent) => {
      if (!parent || i === undefined) return;
      const value = node.value.replace(
        /!?\[\[([^\]\n|]+)(?:\|([^\]\n]+))?\]\]/g,
        (_, target, alias) => alias || target.split("/").pop(),
      );
      node.value = value;
      const parts: PhrasingContent[] = [];
      let start = 0;
      for (const match of value.matchAll(/==([^=\n]+)==/g)) {
        parts.push({ type: "text", value: value.slice(start, match.index) });
        parts.push({
          type: "emphasis",
          data: { hName: "mark" },
          children: [{ type: "text", value: match[1]! }],
        });
        start = match.index + match[0].length;
      }
      if (!parts.length) return;
      parts.push({ type: "text", value: value.slice(start) });
      parent.children.splice(i, 1, ...parts);
      return i + parts.length;
    });
  };
}

const plugins = [remarkFrontmatter, remarkGfm, studyNotes];
const blockPlugins = [...plugins, remarkBreaks];
const components: Components = {
  // A API entrega ilustrações autorizadas separadamente. Referências não fazem requisições.
  img: ({ alt }) => (alt ? <span className="md-alt">{alt}</span> : null),
  a: ({ children }) => <span>{children}</span>,
  h1: ({ children }) => <h3>{children}</h3>,
  h2: ({ children }) => <h3>{children}</h3>,
  h3: ({ children }) => <h4>{children}</h4>,
  h4: ({ children }) => <h5>{children}</h5>,
  h5: ({ children }) => <h6>{children}</h6>,
  table: ({ children }) => (
    <div
      className="md-scroll"
      role="region"
      aria-label="Tabela da aula"
      tabIndex={0}
    >
      <table>{children}</table>
    </div>
  ),
  pre: ({ children }) => <pre tabIndex={0}>{children}</pre>,
};

const inlineTags = [
  "strong",
  "em",
  "code",
  "mark",
  "del",
  "br",
  "img",
  "sub",
  "sup",
];

export const InlineMarkdown = memo(function InlineMarkdown({
  text,
}: {
  text?: string | null;
}) {
  if (!text) return null;
  if (!/[\n*_`~#<\[=\\&]/.test(text)) return <>{text}</>;
  return (
    <span className="md-inline">
      <Markdown
        remarkPlugins={plugins}
        skipHtml
        components={components}
        allowedElements={inlineTags}
        unwrapDisallowed
      >
        {text.replace(/\s*\{#[\w-]+\}$/, "")}
      </Markdown>
    </span>
  );
});

function headingKey(value: string) {
  return value
    .trim()
    .replace(/^#{1,6}\s+/, "")
    .replace(/\s*\{#[\w-]+\}$/, "")
    .replace(/[*_`]/g, "")
    .trim();
}

export const StudyMarkdown = memo(function StudyMarkdown({
  text,
  title,
}: {
  text: string;
  title?: string;
}) {
  // A importação pode conservar o título no início do corpo da seção.
  const source = text.replace(/^\uFEFF/, "").replace(/\r\n?/g, "\n");
  const first = /^\s*#{1,6}[ \t]+[^\n]+/.exec(source);
  const body =
    title && first && headingKey(first[0]) === headingKey(title)
      ? source.slice(first[0].length)
      : source;
  return (
    <div className="study-markdown">
      <Markdown remarkPlugins={blockPlugins} components={components} skipHtml>
        {body}
      </Markdown>
    </div>
  );
});
