"""Запросы к публикациям и их тегам."""


class PostRepository:
    POST_QUERY = """
        SELECT posts.id, posts.user_id, posts.title, posts.content, posts.created_at, users.username AS author
        FROM posts JOIN users ON users.id = posts.user_id
    """

    def __init__(self, connection):
        self.connection = connection

    def list(self, author="", search=""):
        query = self.POST_QUERY
        conditions = []
        parameters = []
        if author:
            conditions.append("users.username = ?")
            parameters.append(author)
        if search:
            conditions.append("instr(casefold(posts.title), ?) > 0")
            parameters.append(search)
        if conditions:
            query += " WHERE " + " AND ".join(conditions)
        query += " ORDER BY posts.id DESC"
        return self.connection.execute(query, parameters).fetchall()

    def get(self, post_id):
        return self.connection.execute(self.POST_QUERY + " WHERE posts.id = ?", (str(post_id),)).fetchone()

    def find_by_author_and_title(self, user_id, title):
        return self.connection.execute(
            "SELECT id FROM posts WHERE user_id = ? AND title = ?", (user_id, title)
        ).fetchone()

    def create(self, user_id, title, content):
        cursor = self.connection.execute(
            "INSERT INTO posts (user_id, title, content) VALUES (?, ?, ?)",
            (user_id, title, content),
        )
        return cursor.lastrowid

    def update(self, post_id, title, content):
        self.connection.execute("UPDATE posts SET title = ?, content = ? WHERE id = ?", (title, content, post_id))

    def delete(self, post_id):
        self.connection.execute("DELETE FROM posts WHERE id = ?", (post_id,))

    def list_tags(self, post_id):
        return self.connection.execute(
            """
            SELECT tags.name
            FROM tags JOIN post_tags ON post_tags.tag_id = tags.id
            WHERE post_tags.post_id = ?
            ORDER BY tags.name
            """,
            (post_id,),
        ).fetchall()

    def add_tag(self, post_id, name):
        self.connection.execute("INSERT OR IGNORE INTO tags (name) VALUES (?)", (name,))
        self.connection.execute(
            "INSERT INTO post_tags (post_id, tag_id) SELECT ?, id FROM tags WHERE name = ?",
            (post_id, name),
        )
