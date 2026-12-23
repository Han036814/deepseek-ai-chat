// Markdown 渲染运行时冒烟测试（Node SSR，无需浏览器）
// 运行：node scripts/markdown_smoke.mjs
// 验证 react-markdown + remark-gfm 对常见 Markdown 元素的真实渲染结果

import { createElement } from 'react'
import { renderToStaticMarkup } from 'react-dom/server'
import ReactMarkdown from 'react-markdown'
import remarkGfm from 'remark-gfm'

const samples = [
  { name: '标题', input: '# 一级标题\n## 二级标题', expect: ['<h1', '<h2'] },
  { name: '加粗/斜体', input: '**加粗** 和 *斜体*', expect: ['<strong>加粗</strong>', '<em>斜体</em>'] },
  { name: '行内代码', input: '执行 `npm run build` 命令', expect: ['<code>npm run build</code>'] },
  {
    name: '代码块',
    input: '```python\nprint("hello")\n```',
    expect: ['<pre', '<code'],
  },
  {
    name: '无序列表',
    input: '- 第一项\n- 第二项',
    expect: ['<ul>', '<li>第一项</li>'],
  },
  {
    name: '有序列表',
    input: '1. 第一\n2. 第二',
    expect: ['<ol>', '<li>'],
  },
  {
    name: '链接',
    input: '[GitHub](https://github.com)',
    expect: ['<a', 'href="https://github.com"'],
  },
  {
    name: 'GFM表格',
    input: '| 列A | 列B |\n|---|---|\n| 1 | 2 |',
    expect: ['<table>', '<th', '<td>1</td>'],
  },
  { name: '引用', input: '> 引用内容', expect: ['<blockquote>'] },
  { name: '删除线(GFM)', input: '~~废弃~~', expect: ['<del>废弃</del>'] },
  {
    name: '流式不完整代码块（容错）',
    input: '说明文字\n```js\ncons',
    expect: ['<p>说明文字</p>'],
  },
]

let passed = 0
let failed = 0

for (const { name, input, expect } of samples) {
  try {
    const html = renderToStaticMarkup(
      createElement(ReactMarkdown, { remarkPlugins: [remarkGfm] }, input),
    )
    const ok = expect.every((fragment) => html.includes(fragment))
    if (ok) {
      passed += 1
      console.log(`  PASS  ${name}`)
    } else {
      failed += 1
      console.log(`  FAIL  ${name}\n        期望片段: ${expect.join(', ')}\n        实际输出: ${html.slice(0, 150)}`)
    }
  } catch (e) {
    failed += 1
    console.log(`  FAIL  ${name}  异常: ${e.message}`)
  }
}

console.log(`\n结果: ${passed} 通过, ${failed} 失败`)
process.exit(failed ? 1 : 0)