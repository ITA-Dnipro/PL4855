import AuthCard from "../AuthCard/AuthCard.tsx";
import {type VerificationResult, verifyEmail} from "../../features/auth/verification.api.ts";
import {useState, useRef, useEffect, type SubmitEvent} from "react";
import {Link, useNavigate, useSearchParams} from "react-router";

type Status = 'idle' | 'loading' | VerificationResult

export default function VerifyEmailConfirm() {
    const [searchParams] = useSearchParams()
    const [token] = useState(()=> searchParams.get('token'))
    const [status, setStatus] = useState<Status>(token ? 'loading' : 'idle');
    const requested = useRef(false)
    const navigate = useNavigate()


    useEffect(() => {
        if (status !== 'verified') return
        const timer = setTimeout(() => navigate('/login'), 2000)
        return () => clearTimeout(timer)
    }, [status, navigate]);

    useEffect(() => {
        if (!token || requested.current) return
        requested.current = true
        navigate({search: ''}, {replace: true})
        verifyEmail(token).then(setStatus)
    }, [token, navigate])

    const handleSubmit = async (event: SubmitEvent<HTMLFormElement>) => {
        event.preventDefault()
        const value = String(new FormData(event.currentTarget).get('token')).trim()
        if(!value) return
        setStatus('loading')
        setStatus(await verifyEmail(value))
    }

    if (status === 'idle') {
        return (
            <AuthCard title='Підтвердження пошти'
                      titleId='verify-email-confirm'
                      footer={<button className='btn' type='submit' form='verify-form'>Підтвердити</button>}>
                <form id='verify-form' onSubmit={handleSubmit}>
                    <input className='auth-card__input' name='token' aria-label='Код підтвердження'
                           placeholder='Вставте код з листа'
                           autoComplete='off'
                           required />
                </form>
            </AuthCard>
        )
    }

    if (status === 'loading') {
        return (
            <AuthCard title='Підтвердження пошти' titleId='verify-email-confirm'>
                <p role='status'>Перевіряємо посилання…</p>
            </AuthCard>
        )
    }

    if (status === 'invalid' || status === 'error') return (
        <AuthCard title='Помилка активації'
                  titleId='verify-email-confirm'
                  footer={<>
                      <Link className='btn' to='/resend-verification'>Надіслати лист ще раз</Link>
                      <Link className='btn' to='/login'>Повернутися до входу</Link>
                      <button className='btn' onClick={() => setStatus('idle')}>Спробувати ще раз</button>
                  </>}>
            <p className='verify-email-confirm__text'>
                Під час активації сталася помилка. Спробуйте ще раз або звʼяжіться з
                підтримкою.
            </p>
        </AuthCard>
    )
    return (
        <AuthCard title='Реєстрація завершена!'
                  titleId='verify-email-confirm'
                  footer={<Link className='btn' to='/login'>Повернутися до входу</Link> }>
            <p className='verify-email-confirm__text'>
                Ви успішно підтвердили вказану електронну адресу.
            </p>
        </AuthCard>
    )
}
