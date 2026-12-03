- Don't require location on user account
  - Instead, create "Communities" that are self-contained
  - Membership is requested, then approved by a Community admin
    - Similar to "Gifting in Alta Vista" group, or "Buy Nothing" groups
  - Books can be listed in 0 or many communities at once
  - To change, maybe consider mental model of everything as belonging to one "default" community
- Add Facebook signup/login through Django Allauth
- Allow more than just trades
  - Give-away
  - Loan
  - Others? 
- [ ] Improve search experience
  - [ ] Text search
    - [ ] Add genre filtering
    - [ ] Add sorting (relevance, distance, date added?)
    - [ ] Investigate Postgres text search instead of icontains? Worth it or not?
  - [ ] Map search
    - [ ] Add same capabilities as text search, minus location ones (as map already does that)
    - [ ] Likely add custom Leaflet controls (https://leafletjs.com/examples/extending/extending-3-controls.html#controls)
- [ ] View profile
  - [ ] How many swaps have you made?
  - [x] City
  - [x] Member since ...
- [ ] Add genres to listings
  - [x] Store genres for listings
  - [x] Display genres
  - [ ] Create genre pages? Search by genre?
- [x] Tighter coupling to ISBNs for listings... can populate much better data based on that field
  - [ ] One search field to enter ISBN or title? Then can select based on results from OpenLibrary or Google?
  - [x] Upload picture of barcode? 
- [ ] Add a "wishlist" of books you want, and notify when those become available
  - [ ] Probably want same search by ISBN or title to make sure matches are exact

- [ ] Communities
  - [ ] Create community
  - [ ] Easy way to share community
    - [ ] QR code that will link you to the signup page
  - [ ] Community permissions, just 2 to start with (maybe UNLISTED in future)
    - PUBLIC
    - PRIVATE

- [ ] Nice home page with explainer/FAQs?
1. Join a community
2. List your books
3. Propose swaps
4. Enjoy your new read!
