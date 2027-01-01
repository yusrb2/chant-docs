contract Summarizable:
    summary

enum Category:
    Food
    Transit
    Other

task category_label(c: Category) -> TEXT:
    match c:
        Category.Food -> return "food"
        Category.Transit -> return "transit"
        Category.Other -> return "other"

record Ledger:
    owner: TEXT
    priv income: NUMBER
    priv expense: NUMBER

impl Ledger:
    pub task new(owner: TEXT) -> Self:
        return Self(owner: owner, income: 0, expense: 0)

    pub task add_income(mut self, amount: NUMBER):
        amount <= 0 -> return
        self.income += amount

    pub task add_expense(mut self, amount: NUMBER, cat: Category):
        amount <= 0 -> return
        self.expense += amount
        imm lbl = category_label(cat)
        show "Expense ({lbl}): {amount}"

    pub task balance(self) -> NUMBER:
        return self.income - self.expense

    pub task summary(self) -> TEXT:
        imm b = self.balance()
        return "{self.owner}: balance={b}"

task format_item<T: Summarizable>(x: T) -> TEXT:
    return x.summary()

mut book = Ledger.new("Raka")
book.add_income(200000)
book.add_expense(35000, Category.Food)
book.add_expense(15000, Category.Transit)
show format_item(book)

test "ledger balance math":
    mut l = Ledger.new("Test")
    l.add_income(10000)
    l.add_expense(2500, Category.Other)
    assert_eq(l.balance(), 7500)
