# Swagger UI Screenshot Checklist

Run `uvicorn main:app --reload`, open `http://127.0.0.1:8000/docs`, and save these genuine screenshots in this folder:

- [ ] `01_swagger_home.png` — Full Swagger UI overview showing all endpoints.
- [ ] `02_auth_register_login.png` — Successful user registration and JWT Authorize dialog.
- [ ] `03_create_event.png` — `POST /events` returning `201 Created`.
- [ ] `04_list_filter_events.png` — `GET /events?skip=0&limit=10&title=Python` returning `200 OK`.
- [ ] `05_update_event.png` — `PUT /events/{id}` returning `200 OK`.
- [ ] `06_delete_event.png` — `DELETE /events/{id}` returning `204 No Content`.
- [ ] `07_register_success.png` — `POST /events/{id}/registrations` returning `201 Created`.
- [ ] `08_register_duplicate_409.png` — Duplicate registration returning `409 Conflict`.
- [ ] `09_register_capacity_409.png` — Full capacity event returning `409 Conflict`.
- [ ] `10_pytest_results.png` — Terminal output of `pytest -v` showing all tests passing.
