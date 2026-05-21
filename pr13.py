import psycopg2
from flask import Flask, request, jsonify
from psycopg2.extras import RealDictCursor



DB_CONFIG = {
    'dbname': 'pr11',
    'user': 'postgres',
    'password': 'secret',
    'host': '127.0.0.1',
    'port': '5432'
}


def get_db_connection(db_config):
    return psycopg2.connect(**db_config)

def init_db(db_config):
    try:
        conn = get_db_connection(db_config)
        cur = conn.cursor()
        cur.execute('''
                        CREATE TABLE IF NOT EXISTS authors (
                        id SERIAL PRIMARY KEY,
                        name VARCHAR(255) NOT NULL,
                        birth_year INT
                        );
                    ''')
        cur.execute('''
                    CREATE TABLE IF NOT EXISTS books (
                        id SERIAL PRIMARY KEY,
                        title VARCHAR(255) NOT NULL,
                        genre VARCHAR(100),
                        year_published INT,
                        author_id INT REFERENCES authors(id) ON DELETE SET NULL,
                        created_by VARCHAR(255) NOT NULL
                        );
                    ''')
        conn.commit()
    finally:
        cur.close()
        conn.close()


def create_app(db_config=None):
    """Фабрика застосунків — створює Flask app із заданою конфігурацією БД"""
    app = Flask(__name__)
    app.json.ensure_ascii = False

    if db_config is None:
        db_config = DB_CONFIG

    # Зберігаємо конфігурацію БД у config застосунку
    app.config["DB_CONFIG"] = db_config

    init_db(db_config)

    @app.route('/api/authors', methods=['POST'])
    def create_author():
        data = request.get_json() or {}
        name = data.get('name')
        birth_year = data.get('birth_year')

        if not name or not str(name).strip():
            return jsonify({"error": "field 'name' is required"}), 400

        try:
            conn = get_db_connection(db_config)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute(
                "INSERT INTO authors (name, birth_year) VALUES (%s, %s) RETURNING *;",
                (name, birth_year)
            )
            new_author = cur.fetchone()
            conn.commit()
        except:
            return jsonify({"error": "Author not included"}), 500
        finally:
            cur.close()
            conn.close()
        return jsonify(new_author), 201


    @app.route('/api/authors', methods=['GET'])
    def get_authors():
        try:
            conn = get_db_connection(db_config)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM authors ORDER BY id;")
            authors = cur.fetchall()
        except:
            return jsonify({"error": "Server problem"}), 500
        finally:
            cur.close()
            conn.close()
        return jsonify(authors), 200


    @app.route('/api/authors/<int:id>', methods=['GET'])
    def get_author(id):
        try:
            conn = get_db_connection(db_config)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM authors WHERE id = %s;", (id,))
            author = cur.fetchone()
        except:
            return jsonify({"error": "Server problem"}), 500
        finally:
            cur.close()
            conn.close()

        if not author:
            return jsonify({"error": "Author not found"}), 404
        return jsonify(author), 200


    @app.route('/api/authors/<int:id>', methods=['DELETE'])
    def delete_author(id):
        try:
            conn = get_db_connection(db_config)
            cur = conn.cursor()
            cur.execute("DELETE FROM authors WHERE id = %s;", (id,))
            deleted = cur.rowcount
            conn.commit()
        except:
            return jsonify({"error": "Server problem"}), 500
        finally:
            cur.close()
            conn.close()

        if deleted == 0:
            return jsonify({"error": "Author not found"}), 404
        return '', 204


    @app.route('/api/books', methods=['POST'])
    def create_book():
        data = request.get_json() or {}
        title = data.get('title')
        created_by = data.get('created_by')
        genre = data.get('genre')
        year_published = data.get('year_published')
        author_id = data.get('author_id')

        if not title or not str(title).strip():
            return jsonify({"error": "field 'title' is required"}), 400
        if not created_by or not str(created_by).strip():
            return jsonify({"error": "field 'created_by' is required"}), 400

        try:
            conn = get_db_connection(db_config)
            cur = conn.cursor(cursor_factory=RealDictCursor)

            if author_id is not None:
                cur.execute("SELECT id FROM authors WHERE id = %s;", (author_id,))
                if not cur.fetchone():
                    cur.close()
                    conn.close()
                    return jsonify({"error": f"Author with id {author_id} not found"}), 400

            cur.execute(
                """INSERT INTO books (title, genre, year_published, author_id, created_by)
                   VALUES (%s, %s, %s, %s, %s) RETURNING *;""",
                (title, genre, year_published, author_id, created_by)
            )
            new_book = cur.fetchone()
            conn.commit()
        except:
            return jsonify({"error": "Book not included"}), 500
        finally:
            cur.close()
            conn.close()
        return jsonify(new_book), 201


    @app.route('/api/books', methods=['GET'])
    def get_books():
        genre = request.args.get('genre')
        author_id = request.args.get('author_id')
        q = request.args.get('q')

        query = "SELECT * FROM books WHERE 1=1"
        params = []

        if genre:
            query += " AND genre = %s"
            params.append(genre)
        if author_id:
            query += " AND author_id = %s"
            params.append(author_id)
        if q:
            query += " AND title ILIKE %s"
            params.append(f"%{q}%")

        query += " ORDER BY id;"

        try:
            conn = get_db_connection(db_config)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute(query, tuple(params))
            books = cur.fetchall()
        except:
            return jsonify({"error": "Server problem"}), 500
        finally:
            cur.close()
            conn.close()
        return jsonify(books), 200


    @app.route('/api/books/<int:id>', methods=['GET'])
    def get_book(id):
        try:
            conn = get_db_connection(db_config)
            cur = conn.cursor(cursor_factory=RealDictCursor)
            cur.execute("SELECT * FROM books WHERE id = %s;", (id,))
            book = cur.fetchone()
        except:
            return jsonify({"error": "Server problem"}), 500
        finally:
            cur.close()
            conn.close()

        if not book:
            return jsonify({"error": "Book not found"}), 404
        return jsonify(book), 200


    @app.route('/api/books/<int:id>', methods=['PUT'])
    def update_book(id):
        try:
            data = request.get_json() or {}
            conn = get_db_connection(db_config)
            cur = conn.cursor(cursor_factory=RealDictCursor)

            cur.execute("SELECT * FROM books WHERE id = %s;", (id,))
            if not cur.fetchone():
                cur.close()
                conn.close()
                return jsonify({"error": "Book not found"}), 404

            author_id = data.get('author_id')
            if author_id is not None:
                cur.execute("SELECT id FROM authors WHERE id = %s;", (author_id,))
                if not cur.fetchone():
                    cur.close()
                    conn.close()
                    return jsonify({"error": f"Author with id {author_id} not found"}), 400

            cur.execute("""
                        UPDATE books
                        SET title          = COALESCE(%s, title),
                            genre          = COALESCE(%s, genre),
                            year_published = COALESCE(%s, year_published),
                            author_id      = COALESCE(%s, author_id),
                            created_by     = COALESCE(%s, created_by)
                        WHERE id = %s RETURNING *;
                        """, (data.get('title'), data.get('genre'), data.get('year_published'),
                              author_id, data.get('created_by'), id))

            updated_book = cur.fetchone()
        except:
            return jsonify({"error": "Server problem"}), 500
        finally:
            conn.commit()
            cur.close()
            conn.close()
        return jsonify(updated_book), 200


    @app.route('/api/books/<int:id>', methods=['DELETE'])
    def delete_book(id):
        try:
            conn = get_db_connection(db_config)
            cur = conn.cursor()
            cur.execute("DELETE FROM books WHERE id = %s;", (id,))
            deleted = cur.rowcount
        except:
            return jsonify({"error": "Server problem"}), 500
        finally:
            conn.commit()
            cur.close()
            conn.close()

        if deleted == 0:
            return jsonify({"error": "Book not found"}), 404
        return '', 204


    @app.route('/api/authors/<int:id>/books', methods=['GET'])
    def get_author_books(id):
        try:
            conn = get_db_connection(db_config)
            cur = conn.cursor(cursor_factory=RealDictCursor)

            cur.execute("SELECT id FROM authors WHERE id = %s;", (id,))
            if not cur.fetchone():
                cur.close()
                conn.close()
                return jsonify({"error": "Author not found"}), 404

            cur.execute("SELECT * FROM books WHERE author_id = %s ORDER BY id;", (id,))
            books = cur.fetchall()
        except:
            return jsonify({"error": "Server problem"}), 500
        finally:
            cur.close()
            conn.close()
        return jsonify(books), 200


    @app.route('/api/stats', methods=['GET'])
    def get_stats():
        try:
            conn = get_db_connection(db_config)
            cur = conn.cursor()

            cur.execute("SELECT COUNT(*) FROM books;")
            total_books = cur.fetchone()[0]

            cur.execute("SELECT COUNT(*) FROM authors;")
            total_authors = cur.fetchone()[0]

            cur.execute("SELECT MIN(year_published), MAX(year_published) FROM books;")
            years = cur.fetchone()
            oldest_book_year = years[0]
            newest_book_year = years[1]

            cur.execute("SELECT genre, COUNT(*) FROM books WHERE genre IS NOT NULL GROUP BY genre;")
            genre_stats = cur.fetchall()
            books_by_genre = {row[0]: row[1] for row in genre_stats}
        except:
            return jsonify({"error": "Server problem"}), 500
        finally:
            cur.close()
            conn.close()

        return jsonify({
            "total_books": total_books,
            "total_authors": total_authors,
            "books_by_genre": books_by_genre,
            "oldest_book_year": oldest_book_year,
            "newest_book_year": newest_book_year
        }), 200
    return app

if __name__ == "__main__":
    app = create_app()
    app.run(debug=True)