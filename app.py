from datetime import date

from flask import Flask, render_template, request, redirect, url_for, flash, jsonify

import database as db

app = Flask(__name__)
app.secret_key = "expense-tracker-secret"
db.init_db()


@app.route("/")
def index():
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    q = request.args.get("q", "").strip().lower()
    cat = request.args.get("cat", "")

    conn = db.get_conn()
    total_income = conn.execute(
        "SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE type='income' AND substr(date,1,7)=?",
        (month,),
    ).fetchone()["s"]
    total_expense = conn.execute(
        "SELECT COALESCE(SUM(amount),0) s FROM transactions WHERE type='expense' AND substr(date,1,7)=?",
        (month,),
    ).fetchone()["s"]

    query = "SELECT * FROM transactions WHERE substr(date,1,7)=?"
    params = [month]
    if q:
        query += " AND (description LIKE ? OR category LIKE ?)"
        params += [f"%{q}%", f"%{q}%"]
    if cat:
        query += " AND category=?"
        params.append(cat)
    query += " ORDER BY date DESC, id DESC"
    transactions = conn.execute(query, params).fetchall()
    conn.close()

    return render_template(
        "index.html",
        transactions=transactions,
        total_income=total_income,
        total_expense=total_expense,
        balance=total_income - total_expense,
        month=month,
        categories=db.CATEGORIES,
        q=q,
        cat=cat,
        today=date.today().isoformat(),
    )


@app.route("/add", methods=["POST"])
def add():
    ttype = request.form.get("type", "expense")
    try:
        amount = float(request.form.get("amount", 0))
    except ValueError:
        amount = 0
    category = request.form.get("category", "Other")
    desc = request.form.get("description", "").strip()
    tdate = request.form.get("date") or date.today().isoformat()

    if amount <= 0:
        flash("Please enter a valid amount greater than 0.", "error")
    else:
        conn = db.get_conn()
        conn.execute(
            "INSERT INTO transactions (type, amount, category, description, date) VALUES (?,?,?,?,?)",
            (ttype, amount, category, desc, tdate),
        )
        conn.commit()
        conn.close()
        flash(f"{'Income' if ttype=='income' else 'Expense'} of {amount:.2f} added!", "success")
    return redirect(url_for("index", month=tdate[:7]))


@app.route("/delete/<int:tid>")
def delete(tid):
    conn = db.get_conn()
    conn.execute("DELETE FROM transactions WHERE id=?", (tid,))
    conn.commit()
    conn.close()
    flash("Transaction deleted.", "success")
    return redirect(request.referrer or url_for("index"))


@app.route("/api/stats")
def stats():
    month = request.args.get("month") or date.today().strftime("%Y-%m")
    conn = db.get_conn()
    by_cat = conn.execute(
        """SELECT COALESCE(category,'Other') category, COALESCE(SUM(amount),0) total
           FROM transactions WHERE type='expense' AND substr(date,1,7)=?
           GROUP BY category ORDER BY total DESC""",
        (month,),
    ).fetchall()
    daily = conn.execute(
        """SELECT date, COALESCE(SUM(CASE WHEN type='expense' THEN amount ELSE 0 END),0) expense,
                  COALESCE(SUM(CASE WHEN type='income' THEN amount ELSE 0 END),0) income
           FROM transactions WHERE substr(date,1,7)=?
           GROUP BY date ORDER BY date""",
        (month,),
    ).fetchall()
    conn.close()
    return jsonify({
        "by_category": [dict(r) for r in by_cat],
        "daily": [dict(r) for r in daily],
    })


if __name__ == "__main__":
    app.run(debug=True)
