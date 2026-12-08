import styles from "./style.module.css"
import { useEffect, useState } from "react"
import { Title } from "../../components/title_navigate"
import infoService from "../../api/infoService"
import axios from "axios"

export const InfoPage = () => {
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [warning, setWarning] = useState("")
  const [updatedAt, setUpdatedAt] = useState("")
  const [rates, setRates] = useState<Record<string, number>>({})

  useEffect(() => {
    fetchItems()
  }, [])

  const fetchItems = async () => {
    try {
      setLoading(true)
      setError("")
      const res = await infoService.getExchange()
      setRates(res.rates)
      setUpdatedAt(res.updated_at)
      setWarning(res.stale ? (res.message || "Обновление временно недоступно.") : "")
    } catch (err) {
      const detail = axios.isAxiosError(err) ? err.response?.data?.detail : undefined
      setError(typeof detail === "string" ? detail : "Курсы валют временно недоступны. Попробуйте позже.")
    } finally {
      setLoading(false)
    }
  }

  return (
    <>
      <div className={styles.page}>
        <Title title={"Курсы валют"} />
        {loading && <p role="status">Загрузка курсов валют...</p>}
        {error && <p role="alert">{error}</p>}
        {warning && <p role="status">{warning} Показаны последние полученные курсы.</p>}
        {updatedAt && <p>Данные на {new Date(updatedAt).toLocaleString("ru-RU")}</p>}
        {!loading && !error && <p>Курс за 1 единицу валюты в RUB. Обновление — не чаще одного раза в 6 часов.</p>}
        <div className={styles.main}>
          <div className={styles.info}>
            <div className={styles.scroll}>
              {Object.entries(rates).map(([currency, value]) => (
                <div key={currency}>
                  {currency}: {value.toLocaleString("ru-RU", { maximumFractionDigits: 4 })} RUB
                </div>
              ))}
            </div>
          </div>
        </div>
      </div>
    </>
  )
}
