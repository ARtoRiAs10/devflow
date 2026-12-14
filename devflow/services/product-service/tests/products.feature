Feature: Product catalogue and stock
  As a catalogue operator
  I want products with stock levels I can adjust safely
  So that stock never goes negative, even under concurrent updates

  Scenario: Create then adjust stock within bounds
    Given a product with stock 10 and sku "WGT-100"
    When I add 5 units of stock
    Then the product stock is 15

  Scenario: Stock cannot be driven negative
    Given a product with stock 3 and sku "WGT-200"
    When I remove 10 units of stock
    Then the response is 400
    And the product stock is unchanged

  Scenario: Invalid pricing is rejected on update as on create
    Given a product with sku "WGT-300"
    When I update its price to -4.99
    Then the response is 422
