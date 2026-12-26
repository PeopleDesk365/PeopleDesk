import { useEffect, useRef, useState } from 'react'
import { VStack, HStack } from '@astryxdesign/core/Layout'
import { Center } from '@astryxdesign/core/Center'
import { Text, Heading } from '@astryxdesign/core/Text'
import { Button } from '@astryxdesign/core/Button'
import { Icon } from '@astryxdesign/core/Icon'
import { rtlStyles } from '@astryxdesign/core/utils'
import { ArrowRightIcon } from '@heroicons/react/20/solid'
import { logout, me, type Me } from '../api'

const features = [
  ['Employees', 'Find a colleague.', 'Search by name or employee code. Open a profile to find work contact details, job title and reporting manager.'],
  ['Departments', 'See who works together.', 'Explore a department and find the people on its team.'],
  ['Employee lifecycle', 'Follow each change.', 'See when someone joined, whether they’re serving notice and when their last day is. Past records stay available after they leave.'],
  ['Leave requests', 'Plan for time off.', 'Check the dates on a leave request and see whether it’s pending, approved or declined.'],
] as const

function FeatureList() {
  const track = useRef<HTMLElement>(null)
  const [active, setActive] = useState(0)

  useEffect(() => {
    const section = track.current!
    const media = window.matchMedia('(min-width: 48rem) and (min-height: 32rem) and (prefers-reduced-motion: no-preference)')
    let frame = 0
    const update = () => {
      frame = 0
      if (!media.matches) return
      const { top, height } = section.getBoundingClientRect()
      const distance = height - window.innerHeight
      if (distance <= 0) return
      const step = Math.floor((-top / distance) * features.length)
      setActive(Math.max(0, Math.min(features.length - 1, step)))
    }
    const schedule = () => {
      if (!frame) frame = requestAnimationFrame(update)
    }
    update()
    window.addEventListener('scroll', schedule)
    window.addEventListener('resize', schedule)
    return () => {
      cancelAnimationFrame(frame)
      window.removeEventListener('scroll', schedule)
      window.removeEventListener('resize', schedule)
    }
  }, [])

  function choose(index: number) {
    const { top, height } = track.current!.getBoundingClientRect()
    const distance = height - window.innerHeight
    if (distance > 0 && getComputedStyle(track.current!.firstElementChild!).position === 'sticky') {
      window.scrollBy({ top: top + distance * (index + 0.5) / features.length, behavior: 'instant' })
    }
    setActive(index)
  }

  return (
    <section id="features" ref={track} aria-label="Features" tabIndex={-1}>
      <section className="pd-stage">
        <nav aria-label="Explore features">
          {features.map(([name], i) => (
            <button key={name} aria-pressed={active === i} aria-controls="pd-description"
              onClick={() => choose(i)}>{name}</button>
          ))}
        </nav>
        <article id="pd-description" aria-live="polite" aria-atomic="true">
          <VStack key={active} gap={3}>
            <Heading level={2}>{features[active][1]}</Heading>
            <Text color="secondary">{features[active][2]}</Text>
          </VStack>
        </article>
      </section>
    </section>
  )
}

export default function Landing() {
  // undefined while checking, null when signed out.
  const [user, setUser] = useState<Me | null | undefined>(undefined)

  useEffect(() => {
    me().then(setUser)
  }, [])

  const handleLogout = async () => {
    await logout().catch(() => undefined) // signed out locally even if the server is unreachable
    setUser(null)
  }

  return (
    <main className="pd-home" id="overview">
      <header>
        <a href="#overview">PeopleDesk</a>
        <nav aria-label="Main">
          <a href="#features">Features</a>
          {user === null && <Button label="Log in" href="/login" variant="secondary" />}
        </nav>
      </header>
      <Center axis="both" padding={6} minHeight="100vh">
        <VStack gap={6} hAlign="center" maxWidth={1050}>
          <VStack gap={3} hAlign="center">
            <Heading level={1} type="display-2" justify="center" textWrap="balance">
              Your people.<br />Beautifully organized.
            </Heading>
            <Text type="body" color="secondary" justify="center" textWrap="balance">
              Keep employee records and departments together in PeopleDesk.
            </Text>
          </VStack>

          {user === null && (
            <HStack gap={3}>
              <Button
                label="Get started"
                variant="primary"
                href="/signup"
                endContent={
                  <Icon icon={ArrowRightIcon} size="sm" color="inherit" xstyle={rtlStyles.mirror} />
                }
              />
              <Button label="Log in" variant="secondary" href="/login" />
            </HStack>
          )}

          {user && (
            <VStack gap={3} hAlign="center">
              <Text type="supporting" color="secondary">
                Signed in as {user.email}
              </Text>
              <Button label="Log out" variant="secondary" onClick={handleLogout} />
            </VStack>
          )}
        </VStack>
      </Center>
      <section className="pd-intro">
        <Heading level={2} justify="center">Explore PeopleDesk</Heading>
      </section>
      <FeatureList />
      <section className="pd-band">
        <Heading level={2} justify="center">Your organization’s workspace</Heading>
        <Text color="secondary" justify="center">Each organization has its own workspace. Signing in connects you to the organization linked to your account.</Text>
      </section>
      {user === null && (
        <section className="pd-band">
          <Heading level={2} justify="center">Set up your workspace.</Heading>
          <Text color="secondary" justify="center">Enter your organization name, email and password to create the owner account.</Text>
          <Button label="Create an organization" variant="primary" href="/signup" />
        </section>
      )}
      <footer>
        <a href="#overview">PeopleDesk</a>
        <nav aria-label="Footer">
          <a href="#features">Features</a>
          {user === null && <a href="/login">Log in</a>}
        </nav>
      </footer>
    </main>
  )
}
