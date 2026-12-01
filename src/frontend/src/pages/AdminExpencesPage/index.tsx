import styles from "./style.module.css"
import { useEffect, useState } from "react"
import statService from "../../api/statService"
import { Title } from "../../components/title_navigate"
import { validateStatisticsParams } from "../../utils/statisticsValidation"


export const AdminExpencesPage = () => {

  const [year, setYear] = useState(0)
  const [infoType, setInfoType] = useState("")
  const [month, setMonth] = useState("")
  const [loading, setLoading] = useState(true)
  const [error, setError] = useState("")
  const [searchResult, setSearchResult] = useState("")
  const [errorLabel, setErrorLabel] = useState<string>("")
  useEffect(() => {
    fetchItems()
  }, [])

  const fetchSearch = async () => {
    const validationError = validateStatisticsParams(infoType, year, month)
    if (validationError) {
      setErrorLabel(validationError)
      return
    }

    setErrorLabel("")
    try {
      const res = await statService.getStat("e", infoType, year, month)
      setSearchResult(`Результат: ${res.value}, количество пользователей: ${res.count}`)
    } catch (err) {
      setErrorLabel("Поиск не удался")
      console.log("Error:", err)
    }
  }

  const fetchItems = async () => {
    try {
      setLoading(true)
      setSearchResult("Задайте параметры")
    } catch (err) {
      setError("Не удалось загрузить страницу")
      console.log("Error:", err)
    } finally {
      setLoading(false)
    }
  }

  if (loading) {
    return <div>Загрузка...</div>
  }

  if (error) {
    return <div style={{ color: "red" }}>{error}</div>
  }

  return (
    <>
      <div className={styles.page}>
        <Title title="Расходы пользователей"/>
        <div style={{ color: "red" }}>{errorLabel}</div>
        <div className={styles.main}>
          <div className={styles.search}>
            <h1 className={styles.text_center}>Сумма или среднее</h1>

            <select
              aria-label="Показатель"
              className={styles.category_list}
              value={infoType}
              onChange={(e) => setInfoType(e.target.value)}
            >
              <option value="">Выберите</option>
              <option>Сумма</option>
              <option>Среднее</option>
            </select>

            <h1>Период</h1>
            <div className={styles.period}>
              <div className={styles.periodpart}>
                <select
                  aria-label="Год"
                  className={styles.list}
                  value={year || ""}
                  onChange={(e) => setYear(Number(e.target.value))}
                >
                  <option value="">Год</option>
                  {Array.from({ length: 5 }, (_, i) => new Date().getFullYear() - i).map((item, index) => (
                    <option key={index} value={item}>
                      {item}
                    </option>
                  ))}
                </select>
              </div>
              <div>
                <select
                  aria-label="Месяц"
                  name="selectedCategory"
                  className={styles.list}
                  value={month}
                  onChange={(e) => {
                    setMonth(e.target.value)
                  }}
                >
                  <option value="">Месяц</option>
                  {[
                    "Все",
                    "Январь",
                    "Февраль",
                    "Март",
                    "Апрель",
                    "Май",
                    "Июнь",
                    "Июль",
                    "Август",
                    "Сентябрь",
                    "Октябрь",
                    "Ноябрь",
                    "Декабрь",
                  ].map((item, index) => (
                    <option key={index} value={item}>
                      {item}
                    </option>
                  ))}
                </select>
              </div>
            </div>
            <button className={styles.btn} onClick={fetchSearch}>
              Найти
            </button>
            
          </div>

          <div className={styles.info}>
            <h1>{searchResult}</h1>
          </div>
        </div>
      </div>
      
    </>
  )
}
