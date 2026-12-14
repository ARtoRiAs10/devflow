Feature: User registration and lifecycle
  As a platform operator
  I want users registerable, listable and soft-deletable via the API
  So that accounts can be managed without hard-deleting records

  Scenario: Register then fetch a user
    Given a new user "alice" with email "alice@example.com"
    When I register the user
    Then the response is 201 with an id
    And fetching the user returns the same email

  Scenario: Duplicate email is rejected
    Given a registered user with email "bob@example.com"
    When I register another user with the same email
    Then the response is 409

  Scenario: Soft-deleted users disappear from the active list
    Given a registered user "carol"
    When I delete the user
    Then the user is absent from the active list
    But fetching by id shows is_active false
