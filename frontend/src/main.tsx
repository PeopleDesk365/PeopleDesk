import { StrictMode, type ComponentProps } from 'react'
import { createRoot } from 'react-dom/client'
import { BrowserRouter, Link } from 'react-router'
import { LinkProvider } from '@astryxdesign/core/Link'
import { Theme } from '@astryxdesign/core/theme'
import './index.css'
import { defaultThemeSlug, themes } from './astryx-themes'
import App from './App.tsx'

// Astryx links pass `href`; React Router's Link takes `to`. In-app paths navigate
// without a page reload; anything else stays a normal anchor.
function RouterLink({ href, ...rest }: { href: string } & Omit<ComponentProps<'a'>, 'href'>) {
  return href.startsWith('/') ? <Link to={href} {...rest} /> : <a href={href} {...rest} />
}

createRoot(document.getElementById('root')!).render(
  <StrictMode>
    <BrowserRouter>
      <LinkProvider component={RouterLink}>
        <Theme theme={themes[defaultThemeSlug]} mode="dark">
          <App />
        </Theme>
      </LinkProvider>
    </BrowserRouter>
  </StrictMode>,
)
