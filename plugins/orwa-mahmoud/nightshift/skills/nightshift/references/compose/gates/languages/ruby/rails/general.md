# Rails — a Gemfile that requires rails

## Detect

`bin/rails` beside `config/application.rb`, or a `Gemfile` that requires `rails`, per top-level package directory.

Match: stack

## Item gate

`bundle check`, then `bin/rails test` when a `test/` directory exists. Otherwise `bundle exec rspec` when the bundle includes rspec. Add `bin/rails zeitwerk:check`. Add `bundle exec rubocop` when the bundle includes rubocop.

## Site inspection

`bin/brakeman` or `bundle exec brakeman` when brakeman is in the bundle. Coverage when the project already configures simplecov.

## Notes

Use the project's Ruby and Bundler. `bin/rails test` runs the app's test suite. `bin/rails zeitwerk:check` checks that constants load.
