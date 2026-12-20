import {useState, useEffect} from "react";
import "./ForWhomGrid.css"
import type { ForWhomCard } from "./types"
import { forWhomMock } from "./mockData"

export default function ForWhomGrid () {

    const [forWhom, setForWhom] = useState<ForWhomCard[]>([]);

    useEffect(() => {
        async function fetchForWhom() {
            const url = `${import.meta.env.VITE_API_URL}/api/content/landing/`;
            try {
                const response = await fetch(url)
                if (!response.ok) {
                    throw Error(`Response status: ${response.statusText}`)
                }
                const result = await response.json()
                if (!Array.isArray(result?.for_whom)) {
                    throw new Error('Invalid API response: for_whom is not an array')
                }
                setForWhom(result.for_whom)
            }
            catch (error) {
                console.error(error)
                setForWhom(forWhomMock)
            }
        }
        fetchForWhom()
    }, [])

    return (
        <section className="for-whom-grid">
            <div className="for-whom-grid__wrapper container">
                <h2 className="for-whom-grid__title">Для кого</h2>
                <ul className="for-whom-grid__list">
                    {forWhom.map((card)=>(
                        <li key={card.title} className="for-whom-grid__card">
                            <svg className='for-whom-grid__icon' aria-hidden='true'>
                                <use href={`/icons.svg#${card.icon}`}/>
                            </svg>
                            <h3 className="for-whom-grid__card-title">{card.title}</h3>
                        </li>
                    ) )}
                </ul>
            </div>
        </section>
    )
}
