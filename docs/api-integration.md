# Что сделать на фронте

Список составлен по коду `apps/web` и по тому, что уже есть на бэке. Сначала правки существующих экранов, потом новые экраны.

## Правки существующих экранов (часть Р1)

**1. Ошибки: показывать `message` с бэка и учитывать `resolution`**
- Сейчас все ошибки API приходят в одном виде: `{code, message, resolution?, fields?}`. Тексты понятные, коды наружу не нужны.
- В `shared/http/httpClient.ts` (строка ~56) нужно передавать `body.resolution` в `DomainError`. В `shared/domain/types.ts` добавить поле `resolution?: string`.
- Из `MESSAGES` в `shared/domain/errors.ts` надо убрать `validation_error`, `internal_error`, `wallet_unavailable`, `wallet_timeout`: бэк теперь отдаёт эти тексты сам. Оставить только свои: `network_error`, `server_unavailable`, `too_many_attempts`.
- Ошибки валидации полей (`fields`) приходят уже без префикса «Value error, ».
- На входе, при вводе кода, пароля кошелька и в мастере настройки бэк больше не говорит, какое поле неверно. Приходит один общий код, например `invalid_credentials`. Его показываем над формой, не у поля.

**2. Общий компонент причины `<ProblemNote problem={...} />`**
- Тип: `Problem = { code: string; message: string; resolution: 'wait' | 'top_up' | 'unlock_wallet' | 'check_server' | 'employee' | 'accountant' }`. Его же можно использовать для ошибок.
- Компонент показывает `message` и, в зависимости от `resolution`, кнопку или подсказку:

| `resolution` | Что показать |
|---|---|
| `wait` | серая пометка «Ожидает», иконка часов |
| `top_up` | кнопка «Пополнить» на страницу счёта (TopUpCard) |
| `unlock_wallet` | кнопка «Разблокировать», открывает существующий диалог разблокировки |
| `check_server` | «Сообщите администратору сервера» |
| `employee` | «Ждём действий сотрудника» |
| `accountant` | ссылка на карточку сотрудника или период |

- Компонент нужен на всех экранах ниже.

**3. Страница выплат (`features/payouts`)**
- В `payoutsApi.ts` добавить `problem: Problem | null` в DTO.
- В `PayoutsPage.tsx` (строка 47) вместо `{payout.errorCode}` вывести `<ProblemNote problem={payout.problem} />`.
- У отправленных и подтверждённых выплат `problem` равен `null`.

**4. Периоды (`features/payroll`)**
- Новые поля в ответе периода:
  - `progress: {total, confirmed, in_progress, waiting, failed}`;
  - `problem`: главная причина, почему период стоит.
- В `PeriodCard.tsx` показать прогресс (например, «3 из 5 подтверждено, 2 ждут») и `ProblemNote`.
- Автообновление: в `usePayrollPeriods` добавить `refetchInterval`, пока есть период в статусе `approved` или `processing`:
  ```ts
  refetchInterval: (q) => q.state.data?.some(p => ['approved','processing'].includes(p.status)) ? 15_000 : false
  ```
- Имена полей в предпросмотре я уже поменял в `payrollApi.ts`: `full_name`, `fiat_amount`, `amount_zat`, `rate`, `network_fee_zat`, `total_zat` и т.д. Доменные типы фронта не менялись.

**5. Состояние кошелька и денег: `GET /api/account/health`**
- Опрашивать раз в 15–30 секунд. Ответ всегда 200, причины лежат в `problems[]`.
- `WalletIndicator` в шапке: зелёный, если `ok`, иначе жёлтый или красный и первая причина.
- На странице счёта баннер со списком `problems` и «Не хватает X ZEC» из `shortfall_zat`.
- Там же: `waiting_payouts` и `waiting_payouts_zat` (сколько выплат ждут и на какую сумму).

**6. День выплаты (сделано)**
- Поля даты и времени в настройках зарплаты убраны: бэк их больше не принимает.
- Выплаты одобренного периода стартуют сами в первый день выплаты компании (`payout_day` в настройках) в день окончания периода или после него, в 09:00 по часовому поясу компании. Поле периода `payout_starts_at`.
- Кнопка «Send payouts» отправляет сразу, не дожидаясь этого дня. Пока период ждёт, у него `problem` с кодом `waiting_for_payout_day`.

**7. Dockerfile для фронта (сделано)**
- nginx раздаёт сборку и проксирует `/api`, на сервере перед ним Caddy с HTTPS.

## Новые экраны (функции Р2, бэк готов)

**Сотрудник**

| Экран | API | Что показать |
|---|---|---|
| Мои выплаты | `GET /api/employee/payouts` | Список: сумма в ZEC и фиате, курс, статус, txid. У ждущих выплат `problem`. Если `resolution: employee`, ссылка на страницу адреса или ZNS. Про деньги компании сотруднику не пишется. |
| Мои листки | `GET /api/documents/my/payslips`, `.../{payout_id}`, `.../{payout_id}/chain-check` | Листок по выплате. Кнопка «Проверить в блокчейне»: при `status: match` зелёная галочка, иначе `ProblemNote`. |
| Справки о доходе | `POST /api/documents/my/certificates` `{payout_id}`, `GET /api/documents/my/certificates`, `GET .../{id}` | Кнопка «Получить справку» у подтверждённой выплаты. Скачивание поля `document` как `.json` (этот файл отдают в банк). |
| ZNS-имя | `GET`/`PUT`/`DELETE /api/employee/zns`, `POST /api/employee/zns/reverify` | Привязать имя `{name}`. Если `test_transfer_sent`, показать ввод кода (тот же, что для адреса: `POST /api/employee/address/confirm`). Если `status: changed`, кнопка «Подтвердить новый адрес» (reverify). У привязки есть `problem`. |

**Банк (без входа, PublicLayout)**

| Экран | API | Что показать |
|---|---|---|
| Проверка справки, маршрут `/verify` | `POST /api/verify/certificate` (тело — содержимое загруженного JSON) | Загрузка файла. В ответе `status` и `checks`, показать «Подлинная / Истекла / Подделка» и список проверок. |

**Бухгалтер**

| Экран | API | Что показать |
|---|---|---|
| Бонусы | `POST /api/bonuses`, `GET /api/bonuses`, `POST /api/bonuses/{id}/pay`, `POST /api/bonuses/{id}/cancel` | Форма: сотрудник, сумма, причина. Список со статусами. Бонус ждёт зарплат: у выплаты будет `problem` с кодом `salaries_first`. |
| Отчёты | `GET /api/reports/taxes?year=&rate_percent=`, `GET /api/reports/forecast?months=3` | Налоги: таблица `lines` (`full_name`, `fiat_amount`, `amount_zat`, `estimated_tax`), итоги и `disclaimer`. Прогноз: по месяцам `need_zat` и `balance_after_zat` (отрицательное — нехватка), `months_covered`, `shortfall_zat`. |
| Аудит-пакет | `GET /api/documents/periods/{id}/audit-package` | Кнопка «Скачать ZIP» у периода. Нужен свежий пароль: при `password_confirmation_required` открыть существующий `PasswordDialog` и повторить запрос. Файл скачивать как blob. |
| ZNS-имена команды | `GET /api/zns/bindings`, `POST /api/zns/refresh` | Список: сотрудник, имя, статус, `problem` (адресов нет). Кнопка «Проверить изменения» показывает `checked`/`changed`/`failed`. |
| Оповещения | `GET /api/notifications`, `POST /api/notifications/test` | «Telegram настроен: да/нет» (`configured`), кнопка «Тест» показывает `delivered`. |

## Порядок, если времени мало

1. `ProblemNote`, ошибки, страница выплат, периоды с автообновлением, баннер health (пункты 1–5). Без этого бухгалтер не понимает, что происходит.
2. «Мои выплаты» и «Мои листки» у сотрудника.
3. Справки и страница проверки для банка: это главная «вау-часть» демо.
4. Бонусы, отчёты, аудит-пакет.
5. ZNS-экраны и оповещения.

Что осталось на мне: Dockerfile фронта и релиз, а также поля дат после решения по окнам выплат. По окнам нужно выбрать вариант:
- **(a)** выплаты стартуют в день выплаты компании (`payout_day`), я рекомендую этот;
- **(b)** у каждого сотрудника своё окно;
- **(c)** оставить как есть.