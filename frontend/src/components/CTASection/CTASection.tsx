import { Link } from "react-router";
import './CTASection.css'

export default function CTASection() {

    return (
        <section className="cta-section">
            <div className="cta-section__wrapper container">
                <h2 className="cta-section__title">
                    Майданчик для тих, хто втілює свої ідеї в життя
                </h2>
                <Link className="cta-section__button btn" to='/register'>Долучитися</Link>
            </div>
        </section>
    )
}
