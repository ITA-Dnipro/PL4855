import { Link } from 'react-router'
import AuthCard from '../AuthCard/AuthCard.tsx'
import './VerifyEmailNotice.css'
import { useLocation } from "react-router";

export default function VerifyEmailNotice() {

  const location = useLocation();
  const email = location.state?.email;

  return (
    <AuthCard
      title="Реєстрація майже завершена"
      titleId="verify-email-notice-title"
      footer={<Link className='btn' to="/login">Повернутися до входу</Link>}
    >
        <p className='verify-email-notice__text'>
          На зазначену вами електронну пошту відправлено листа.
          Будь ласка, перейдіть за
          посиланням з листа для підтвердження вказаної електронної адреси.
        </p>

        <p>
          Не отримали листа?{' '}
          <Link className='verify-email-notice__link' to={'/resend-verification'} state={{ email }}>Надіслати ще раз</Link>
        </p>

        <p>
          Маєте код з листа?{' '}
          <Link className='verify-email-notice__link' to='/verify-email/confirm'>Ввести вручну</Link>
        </p>
    </AuthCard>
  )
}
