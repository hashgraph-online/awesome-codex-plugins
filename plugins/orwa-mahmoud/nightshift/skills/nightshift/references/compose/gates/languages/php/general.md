# PHP — composer.json

## Detect

`composer.json`, per top-level package directory. A directory with `artisan` and `laravel/framework` belongs to the Laravel stack.

Match: stack

## Item gate

`composer test` when `composer.json` defines a `test` script. Otherwise `vendor/bin/phpunit` when phpunit is required. Add `vendor/bin/phpstan analyse` when phpstan is required.

## Site inspection

PHPUnit's coverage report when the project already configures one.

## Notes

The commands need PHP and Composer, and `composer install` already run.
