import { Link } from "react-router";

//   Link використовувався для тестування /resend-verification.
//   Прошу під час розробки сторінки Registration врахувати, що /verify-email
//   потребує передачі state: { email }, як показано в прикладі нижче.

export default function Register() {
    return(
        <>
        <h1>Реєстрація</h1>
            <Link to="/verify-email" state={{ email: 'test@example.com' }}>test</Link>
         </>
    )
}
