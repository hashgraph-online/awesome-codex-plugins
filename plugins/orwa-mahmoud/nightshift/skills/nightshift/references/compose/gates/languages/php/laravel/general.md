# Laravel — artisan and laravel/framework

## Detect

`artisan` at the application root and `laravel/framework` required by `composer.json`, per top-level package directory.

Match: stack

## Item gate

`php artisan test`. When `laravel/pint` is required, also `vendor/bin/pint --test`.

## Site inspection

`php artisan test --coverage` when the project has coverage configured. Add `vendor/bin/phpstan analyse` when phpstan is required.

## Notes

The commands need PHP and Composer, and `composer install` already run. `php artisan test` runs the application's PHPUnit suite.
