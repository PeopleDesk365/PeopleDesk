import AccessDemo from './pages/AccessDemo'
import { ViewTransition } from 'react'
import { Navigate, Route, Routes } from 'react-router'
import Backdrop from './Backdrop'
import Landing from './pages/Landing'
import Login from './pages/Login'
import Signup from './pages/Signup'

export default function App() {
  return (
    <>
      {/* Outside the transition, so the snow keeps falling while pages change. */}
      <Backdrop />
      {/* Router navigations run as React transitions, so every page change animates
          (the "page" class is styled in index.css). */}
      <ViewTransition default="page">
        <Routes>
          <Route path="/rbac" element={<AccessDemo />} />
          <Route path="/" element={<Landing />} />
          <Route path="/login" element={<Login />} />
          <Route path="/signup" element={<Signup />} />
          <Route path="*" element={<Navigate to="/" replace />} />
        </Routes>
      </ViewTransition>
    </>
  )
}
