


@app.get("/posts/<int:post_id>")
def get_post(post_id):
    return str(post_id)

# GET /posts/10
# GET /posts/abc
# POST /posts/10
# GET /posts/
# GET /posts/10?q=hello