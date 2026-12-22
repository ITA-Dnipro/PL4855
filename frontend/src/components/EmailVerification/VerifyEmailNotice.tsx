import { Link } from 'react-router'
import AuthCard from './AuthCard'

export default function VerifyEmailNotice() {
  return (
    <AuthCard
      title="Реєстрація майже завершена"
      titleId="verify-email-notice-title"
      footer={<Link to="/login">Повернутися до входу</Link>}
    >
      <p>
        На зазначену вами електронну пошту відправлено листа. Будь ласка, перейдіть за
        посиланням з листа для підтвердження вказаної електронної адреси.
      </p>

        <p>
            Не отримали листа? Надіслати ще раз
        </p>
    </AuthCard>
  )
}
