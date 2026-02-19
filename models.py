from flask_sqlalchemy import SQLAlchemy
from datetime import datetime

db = SQLAlchemy()

# Junction table for film_actor (many-to-many)
film_actor = db.Table('film_actor',
    db.Column('actor_id', db.SmallInteger, db.ForeignKey('actor.actor_id'), primary_key=True),
    db.Column('film_id', db.SmallInteger, db.ForeignKey('film.film_id'), primary_key=True),
    db.Column('last_update', db.TIMESTAMP, default=datetime.utcnow)
)

# Junction table for film_category (many-to-many)
film_category = db.Table('film_category',
    db.Column('film_id', db.SmallInteger, db.ForeignKey('film.film_id'), primary_key=True),
    db.Column('category_id', db.SmallInteger, db.ForeignKey('category.category_id'), primary_key=True),
    db.Column('last_update', db.TIMESTAMP, default=datetime.utcnow)
)


class Film(db.Model):
    __tablename__ = 'film'

    film_id = db.Column(db.SmallInteger, primary_key=True, autoincrement=True)
    title = db.Column(db.String(128), nullable=False, index=True)
    description = db.Column(db.Text)
    release_year = db.Column(db.Integer)
    language_id = db.Column(db.SmallInteger, db.ForeignKey('language.language_id'), nullable=False)
    original_language_id = db.Column(db.SmallInteger, db.ForeignKey('language.language_id'))
    rental_duration = db.Column(db.SmallInteger, default=3, nullable=False)
    rental_rate = db.Column(db.Numeric(4, 2), default=4.99, nullable=False)
    length = db.Column(db.SmallInteger)
    replacement_cost = db.Column(db.Numeric(5, 2), default=19.99, nullable=False)
    rating = db.Column(db.Enum('G', 'PG', 'PG-13', 'R', 'NC-17'), default='G')
    special_features = db.Column(db.String(255))
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    language = db.relationship('Language', foreign_keys=[language_id], backref='films')
    actors = db.relationship('Actor', secondary=film_actor, backref='films', lazy='dynamic')
    categories = db.relationship('Category', secondary=film_category, backref='films', lazy='dynamic')
    inventory_items = db.relationship('Inventory', backref='film', lazy='dynamic')

    def to_dict(self, include_details=False):
        """Convert film to dictionary"""
        data = {
            'film_id': self.film_id,
            'title': self.title,
            'release_year': self.release_year,
            'rental_rate': float(self.rental_rate) if self.rental_rate else None,
            'rating': self.rating,
            'length': self.length
        }

        if include_details:
            data.update({
                'description': self.description,
                'rental_duration': self.rental_duration,
                'replacement_cost': float(self.replacement_cost) if self.replacement_cost else None,
                'special_features': self.special_features,
                'language': self.language.name if self.language else None,
                'actors': [{'actor_id': a.actor_id, 'name': f"{a.first_name} {a.last_name}"}
                          for a in self.actors.limit(10)],
                'categories': [{'category_id': c.category_id, 'name': c.name}
                              for c in self.categories]
            })

        return data


class Actor(db.Model):
    __tablename__ = 'actor'

    actor_id = db.Column(db.SmallInteger, primary_key=True, autoincrement=True)
    first_name = db.Column(db.String(45), nullable=False)
    last_name = db.Column(db.String(45), nullable=False, index=True)
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self, include_films=False):
        """Convert actor to dictionary"""
        data = {
            'actor_id': self.actor_id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'full_name': f"{self.first_name} {self.last_name}"
        }

        if include_films:
            data['films'] = [{'film_id': f.film_id, 'title': f.title}
                            for f in self.films.limit(10)]

        return data


class Category(db.Model):
    __tablename__ = 'category'

    category_id = db.Column(db.SmallInteger, primary_key=True, autoincrement=True)
    name = db.Column(db.String(25), nullable=False)
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        """Convert category to dictionary"""
        return {
            'category_id': self.category_id,
            'name': self.name
        }


class Customer(db.Model):
    __tablename__ = 'customer'

    customer_id = db.Column(db.SmallInteger, primary_key=True, autoincrement=True)
    store_id = db.Column(db.SmallInteger, db.ForeignKey('store.store_id'), nullable=False)
    first_name = db.Column(db.String(45), nullable=False)
    last_name = db.Column(db.String(45), nullable=False, index=True)
    email = db.Column(db.String(50))
    address_id = db.Column(db.SmallInteger, db.ForeignKey('address.address_id'), nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)
    create_date = db.Column(db.DateTime, default=datetime.utcnow, nullable=False)
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    address = db.relationship('Address', backref='customers')
    rentals = db.relationship('Rental', backref='customer', lazy='dynamic',
                            order_by='Rental.rental_date.desc()')

    def to_dict(self, include_rentals=False):
        """Convert customer to dictionary"""
        data = {
            'customer_id': self.customer_id,
            'store_id': self.store_id,
            'first_name': self.first_name,
            'last_name': self.last_name,
            'email': self.email,
            'active': self.active,
            'create_date': self.create_date.isoformat() if self.create_date else None
        }

        if self.address:
            data['address'] = {
                'address': self.address.address,
                'district': self.address.district,
                'city': self.address.city.city if self.address.city else None,
                'postal_code': self.address.postal_code,
                'phone': self.address.phone
            }

        if include_rentals:
            rentals_list = []
            for rental in self.rentals.limit(50):
                rental_data = {
                    'rental_id': rental.rental_id,
                    'rental_date': rental.rental_date.isoformat() if rental.rental_date else None,
                    'return_date': rental.return_date.isoformat() if rental.return_date else None,
                    'film_title': rental.inventory.film.title if rental.inventory and rental.inventory.film else None
                }
                rentals_list.append(rental_data)
            data['rentals'] = rentals_list

        return data


class Rental(db.Model):
    __tablename__ = 'rental'

    rental_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    rental_date = db.Column(db.DateTime, nullable=False)
    inventory_id = db.Column(db.Integer, db.ForeignKey('inventory.inventory_id'), nullable=False)
    customer_id = db.Column(db.SmallInteger, db.ForeignKey('customer.customer_id'), nullable=False)
    return_date = db.Column(db.DateTime)
    staff_id = db.Column(db.SmallInteger, db.ForeignKey('staff.staff_id'), nullable=False)
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    inventory = db.relationship('Inventory', backref='rentals')
    staff = db.relationship('Staff', backref='rentals')

    def to_dict(self):
        """Convert rental to dictionary"""
        return {
            'rental_id': self.rental_id,
            'rental_date': self.rental_date.isoformat() if self.rental_date else None,
            'return_date': self.return_date.isoformat() if self.return_date else None,
            'inventory_id': self.inventory_id,
            'customer_id': self.customer_id,
            'film_title': self.inventory.film.title if self.inventory and self.inventory.film else None
        }


class Inventory(db.Model):
    __tablename__ = 'inventory'

    inventory_id = db.Column(db.Integer, primary_key=True, autoincrement=True)
    film_id = db.Column(db.SmallInteger, db.ForeignKey('film.film_id'), nullable=False)
    store_id = db.Column(db.SmallInteger, db.ForeignKey('store.store_id'), nullable=False)
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    def to_dict(self):
        """Convert inventory to dictionary"""
        return {
            'inventory_id': self.inventory_id,
            'film_id': self.film_id,
            'store_id': self.store_id,
            'film_title': self.film.title if self.film else None
        }


class Language(db.Model):
    __tablename__ = 'language'

    language_id = db.Column(db.SmallInteger, primary_key=True, autoincrement=True)
    name = db.Column(db.String(20), nullable=False)
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)


class Address(db.Model):
    __tablename__ = 'address'

    address_id = db.Column(db.SmallInteger, primary_key=True, autoincrement=True)
    address = db.Column(db.String(50), nullable=False)
    address2 = db.Column(db.String(50))
    district = db.Column(db.String(20), nullable=False)
    city_id = db.Column(db.SmallInteger, db.ForeignKey('city.city_id'), nullable=False)
    postal_code = db.Column(db.String(10))
    phone = db.Column(db.String(20), nullable=False)
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    city = db.relationship('City', backref='addresses')


class City(db.Model):
    __tablename__ = 'city'

    city_id = db.Column(db.SmallInteger, primary_key=True, autoincrement=True)
    city = db.Column(db.String(50), nullable=False)
    country_id = db.Column(db.SmallInteger, db.ForeignKey('country.country_id'), nullable=False)
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)

    # Relationships
    country = db.relationship('Country', backref='cities')


class Country(db.Model):
    __tablename__ = 'country'

    country_id = db.Column(db.SmallInteger, primary_key=True, autoincrement=True)
    country = db.Column(db.String(50), nullable=False)
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)


class Store(db.Model):
    __tablename__ = 'store'

    store_id = db.Column(db.SmallInteger, primary_key=True, autoincrement=True)
    manager_staff_id = db.Column(db.SmallInteger, db.ForeignKey('staff.staff_id'), nullable=False)
    address_id = db.Column(db.SmallInteger, db.ForeignKey('address.address_id'), nullable=False)
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)


class Staff(db.Model):
    __tablename__ = 'staff'

    staff_id = db.Column(db.SmallInteger, primary_key=True, autoincrement=True)
    first_name = db.Column(db.String(45), nullable=False)
    last_name = db.Column(db.String(45), nullable=False)
    address_id = db.Column(db.SmallInteger, db.ForeignKey('address.address_id'), nullable=False)
    email = db.Column(db.String(50))
    store_id = db.Column(db.SmallInteger, db.ForeignKey('store.store_id'), nullable=False)
    active = db.Column(db.Boolean, default=True, nullable=False)
    username = db.Column(db.String(16), nullable=False)
    password = db.Column(db.String(40))
    last_update = db.Column(db.TIMESTAMP, default=datetime.utcnow, onupdate=datetime.utcnow)
