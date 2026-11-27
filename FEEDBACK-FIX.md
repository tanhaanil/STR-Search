# Feedback workflow correction

## User interaction
- The comment is typed once in the deal card.
- Clicking **Thumbs up** immediately submits reaction `up` and the current comment together.
- Clicking **Thumbs down** immediately submits reaction `down` and the current comment together.
- There is no separate reaction-selection or submit step.
- The input is cleared only after the API confirms the write. On failure, the comment remains so the rep can retry.
- The UI distinguishes a failed write from a successful write followed by a failed refresh.

## Product semantics
- A thumbs-up means the client likes the property. If it still passes all hard rules, it remains in ranked recommendations and is marked as liked. It is also listed in **Liked by the client**.
- A thumbs-down means the client passed on the property. It moves to **Passed by the client** and is removed from the recommended list, unless the comment indicates timing only.
- A timing-only thumbs-down does not permanently reject the property; the engine keeps it eligible and adds a rep note.
- A later reaction for the same client/deal takes precedence. For example, down then up restores it to recommendations as liked; up then down moves it to passed.

## Persistence and response
- `POST /feedback` validates the client and deal, stores the reaction and comment in one SQLite transaction, and returns the saved feedback record including its database ID and timestamp.
- Timestamps use microsecond precision; history ordering uses timestamp and insertion ID so rapid reaction changes have deterministic ordering.
- The frontend refreshes the selected client's recommendations after a confirmed write.

## Regression tests
- Thumbs-up stores comment and marks the deal liked.
- Thumbs-down stores comment and moves the deal to the passed list.
- Latest reaction and comment win after a client changes their mind.
- Existing timing-only, ranking-adjustment, and persistence tests remain in place.
