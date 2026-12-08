import { useNavigate } from "react-router-dom"
import authService from "../api/authService"
import styles from "./button.module.css"

export const Main = () => {
  const navigate = useNavigate()

  return (
    <button
      className={styles.btn}
      onClick={() => {
        navigate(authService.hasRole("admin") ? "/admin/main" : "/main")
      }}
    >
      На главную
    </button>
  )
}
