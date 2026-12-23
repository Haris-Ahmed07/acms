import { FaHeartPulse } from 'react-icons/fa6';

/**
 * Centred card with the ACMS logo, shared by the Login and Signup pages.
 */
const AuthLayout = ({ title, subtitle, shaking = false, children }) => (
  <div className="flex w-full min-h-screen items-center justify-center px-4 py-8">
    <div className={`card w-full max-w-md sm:p-8 ${shaking ? 'shake' : ''}`}>
      <div className="mb-6 flex flex-col items-center text-center">
        <span
          className="mb-4 flex h-14 w-14 items-center justify-center rounded-2xl bg-brand-tint text-brand"
          aria-hidden="true"
        >
          <FaHeartPulse size={28} />
        </span>
        <h1 className="text-2xl font-bold">{title}</h1>
        <p className="mt-1 text-sm text-muted">{subtitle}</p>
      </div>
      {children}
    </div>
  </div>
);

export default AuthLayout;
