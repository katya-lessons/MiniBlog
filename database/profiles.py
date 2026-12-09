"""Запросы к профилям и путям аватаров."""


class ProfileRepository:
    def __init__(self, connection):
        self.connection = connection

    def get(self, user_id):
        return self.connection.execute(
            "SELECT full_name, bio, avatar_path FROM profiles WHERE user_id = ?",
            (str(user_id),),
        ).fetchone()

    def create(self, user_id, full_name, bio=""):
        self.connection.execute(
            "INSERT INTO profiles (user_id, full_name, bio) VALUES (?, ?, ?)",
            (user_id, full_name, bio),
        )

    def replace_avatar(self, user_id, avatar_path):
        """Атомарно заменяет путь и возвращает прежнюю запись профиля."""
        with self.connection:
            # Блокируем параллельную замену до чтения прежнего пути.
            self.connection.execute("BEGIN IMMEDIATE")
            profile = self.get(user_id)
            if profile is not None:
                self.connection.execute(
                    "UPDATE profiles SET avatar_path = ? WHERE user_id = ?",
                    (avatar_path, user_id),
                )
        return profile
