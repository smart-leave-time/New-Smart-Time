# Twenty viva questions
Use the answers as prompts. Demonstrate the relevant file or screen whenever possible.

1. What problem does PB-01 solve? It gives each person one sign-in and a view of permitted time records.
2. Why Django? It supports Python models, authentication, templates and tests in one project.
3. Why SQLite? It simplifies local setup. Separate clones have independent data.
4. What is a model? A Python description of stored data and its relationships.
5. What does a migration do? It records a database change so a new installation can reproduce it.
6. Why one manager field? Each employee reports to one manager and a manager may have many employees.
7. Who creates users? Administrators provision accounts. Public signup is outside scope.
8. What is authentication? Checking an account’s identity at sign-in.
9. What is authorization? Deciding which records the identified person may see.
10. Why can Ravi see TS04? It belongs to Ravi and employees can see their own drafts.
11. Why can Anu see TS02? Maya reports to Anu and TS02 is pending review.
12. Why is TS03 absent for Anu? Dev reports to Isha.
13. What is a QuerySet? A Django representation of records selected by a query.
14. How should dashboard totals work? Calculate from the same permitted set used for the table.
15. Why count distinct employees? Two weeks for one employee still represent one person.
16. What does a template do? It turns the permitted data into the page a user sees.
17. What does a repeatable import mean? The same sample IDs can be loaded again without duplicate rows.
18. What is regression testing? Rerunning checks to see whether a change broke prior behaviour.
19. Why confirm the commit? A local run may include files that reviewers have not received.
20. What remains in Sprint 2? Leave management. PB-01 only reads existing time records.
