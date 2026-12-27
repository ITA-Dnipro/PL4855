import { useLocation} from "react-router";
import AuthCard from "../AuthCard/AuthCard.tsx";
import { Link } from "react-router";
import {type ResendResult, resendVerificationFetch} from "../../features/auth/verification.api.ts";
import {useState} from "react";
import type { SubmitEvent } from "react";

type Status = 'idle' | 'sending' | ResendResult

export default function ResendVerification() {

    const location = useLocation();
    const email = location.state?.email;
    const [status, setStatus] = useState<Status>('idle')

    const handleSubmit = async (event: SubmitEvent<HTMLFormElement>) => {
        event.preventDefault();
        const email = String(new FormData(event.currentTarget).get('email')).trim()
        setStatus('sending')
        setStatus(await resendVerificationFetch(email))

    }
    return (
        <AuthCard
            title="Надіслати лист для активації ще раз"
            titleId="resend-verification"
            footer={
                <>
                    <button
                        className="btn"
                        type="submit"
                        form="resend-form"
                        disabled={status === 'sending'}
                    >
                        {status === 'sending' ? 'Надсилаємо…' : 'Надіслати'}
                    </button>
                    <Link className="auth-card-resend-verification__cancel btn"
                          to="/verify-email"
                          state={{email}}>
                        Скасувати
                    </Link>
                </>
            }
        >
            <p>
                Введіть електронну адресу, вказану при реєстрації, для повторного
                надсилання листа. На зазначену вами електронну пошту буде відправлено
                листа з посиланням для активації.
            </p>
            <form id="resend-form" onSubmit={handleSubmit}>
                <label className="auth-card__label" htmlFor="resend-email">
                    Електронна пошта
                </label>
                <input
                    id="resend-email"
                    className="auth-card__input"
                    name="email"
                    type="email"
                    placeholder="Введіть свою електронну пошту"
                    defaultValue={email ?? ''}
                    required
                />
            </form>
            <p role="status">
                {status === 'sent' && 'Лист надіслано. Перевірте пошту.'}
                {status === 'limited' && 'Забагато спроб. Спробуйте пізніше.'}
                {status === 'error' && 'Не вдалося надіслати лист. Спробуйте ще раз.'}
            </p>
        </AuthCard>
    )
}
