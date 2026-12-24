import { describe, expect, it } from 'vitest'
import { renderToStaticMarkup } from 'react-dom/server'
import MarkdownMessage from './MarkdownMessage'

describe('assistant message formatting', () => {
  it('renders headings, bold text, bullets and tables', () => {
    const html = renderToStaticMarkup(<MarkdownMessage content={'## Revenue\n\n**Sales** are steady.\n\n- June: ₹46 lakh\n- July: ₹47 lakh\n\n| Month | Sales |\n| --- | --- |\n| June | ₹46 lakh |'} />)
    expect(html).toContain('<h3')
    expect(html).toContain('<strong')
    expect(html).toContain('<li')
    expect(html).toContain('<table')
    expect(html).not.toContain('**Sales**')
  })

  it('does not render model-supplied HTML or images', () => {
    const html = renderToStaticMarkup(<MarkdownMessage content={'<script>alert(1)</script>\n\n![remote](https://example.com/track.png)'} />)
    expect(html).not.toContain('<script')
    expect(html).not.toContain('<img')
  })
})
