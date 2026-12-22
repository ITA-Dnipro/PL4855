import type {ReactNode} from "react";
import './AuthCard.css'

type AuthCardProps = {
    title: string;
    titleId: string;
    children: ReactNode;
    footer?: ReactNode;
}

export default function AuthCard({title, titleId, children, footer}: AuthCardProps) {

   return (
       <main className="auth-page">
           <section className="auth-card" aria-labelledby={titleId}>
               <h1 className="auth-card__header" id={titleId}>{title}</h1>
               <div className='auth-card__body'>{children}</div>
               {footer && <div className="auth-card__footer btn" >{footer}</div>}
           </section>
       </main>
   )
}