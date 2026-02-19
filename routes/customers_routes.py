from flask import Blueprint, jsonify, request
from sqlalchemy import or_
from datetime import datetime
from models import db, Customer, Address, City, Country

customers_bp = Blueprint('customers', __name__, url_prefix='/api/customers')


@customers_bp.route('', methods=['GET'])
def get_customers():
    """
    Feature 5 & 6: Get all customers with pagination and optional filtering
    Query params:
        - page: page number (default 1)
        - per_page: items per page (default 20)
        - search: search query for ID, first name, or last name
        - customer_id: filter by specific customer ID
        - first_name: filter by first name
        - last_name: filter by last name
    Returns: Paginated list of customers
    """
    try:
        # Get query parameters
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)
        search = request.args.get('search', '').strip()
        customer_id = request.args.get('customer_id', '').strip()
        first_name = request.args.get('first_name', '').strip()
        last_name = request.args.get('last_name', '').strip()

        # Validate pagination
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 20

        # Build base query
        query = Customer.query

        # Apply filters
        if search:
            # Search in customer_id, first_name, or last_name
            try:
                search_id = int(search)
                query = query.filter(
                    or_(
                        Customer.customer_id == search_id,
                        Customer.first_name.ilike(f'%{search}%'),
                        Customer.last_name.ilike(f'%{search}%')
                    )
                )
            except ValueError:
                # Not a number, search only in names
                query = query.filter(
                    or_(
                        Customer.first_name.ilike(f'%{search}%'),
                        Customer.last_name.ilike(f'%{search}%')
                    )
                )

        if customer_id:
            try:
                query = query.filter(Customer.customer_id == int(customer_id))
            except ValueError:
                pass

        if first_name:
            query = query.filter(Customer.first_name.ilike(f'%{first_name}%'))

        if last_name:
            query = query.filter(Customer.last_name.ilike(f'%{last_name}%'))

        # Order by last name, then first name
        query = query.order_by(Customer.last_name, Customer.first_name)

        # Paginate results
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)

        # Convert to response format
        customers = [customer.to_dict() for customer in pagination.items]

        return jsonify({
            'success': True,
            'data': customers,
            'pagination': {
                'page': pagination.page,
                'per_page': pagination.per_page,
                'total': pagination.total,
                'pages': pagination.pages,
                'has_next': pagination.has_next,
                'has_prev': pagination.has_prev
            }
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@customers_bp.route('/<int:customer_id>', methods=['GET'])
def get_customer_details(customer_id):
    """
    Feature 6: Get detailed information about a specific customer
    Args: customer_id - ID of the customer
    Returns: Customer details with rental history
    """
    try:
        customer = Customer.query.get(customer_id)

        if not customer:
            return jsonify({
                'success': False,
                'error': 'Customer not found'
            }), 404

        # Get customer details with rental history
        customer_data = customer.to_dict(include_rentals=True)

        # Add rental statistics
        total_rentals = customer.rentals.count()
        active_rentals = customer.rentals.filter_by(return_date=None).count()

        customer_data['total_rentals'] = total_rentals
        customer_data['active_rentals'] = active_rentals

        return jsonify({
            'success': True,
            'data': customer_data
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@customers_bp.route('', methods=['POST'])
def add_customer():
    """
    Feature 7: Add a new customer
    Request body:
        - first_name: required
        - last_name: required
        - email: optional
        - address: required
        - address2: optional
        - district: required
        - city: required (city name)
        - postal_code: optional
        - phone: required
        - store_id: optional (default 1)
    Returns: Created customer data
    """
    try:
        data = request.get_json()

        # Validate required fields
        required_fields = ['first_name', 'last_name', 'address', 'district', 'city', 'phone']
        for field in required_fields:
            if not data.get(field):
                return jsonify({
                    'success': False,
                    'error': f'Missing required field: {field}'
                }), 400

        # Validate field lengths
        if len(data['first_name']) > 45:
            return jsonify({
                'success': False,
                'error': 'First name must be 45 characters or less'
            }), 400

        if len(data['last_name']) > 45:
            return jsonify({
                'success': False,
                'error': 'Last name must be 45 characters or less'
            }), 400

        if data.get('email') and len(data['email']) > 50:
            return jsonify({
                'success': False,
                'error': 'Email must be 50 characters or less'
            }), 400

        # Find or create city
        city_name = data['city'].strip()
        city = City.query.filter(City.city.ilike(city_name)).first()

        if not city:
            # Create new city (use default country USA - country_id 103)
            # In production, you might want to let user select country
            default_country_id = 103  # USA
            city = City(city=city_name, country_id=default_country_id)
            db.session.add(city)
            db.session.flush()  # Get the city_id

        # Create address
        address = Address(
            address=data['address'],
            address2=data.get('address2'),
            district=data['district'],
            city_id=city.city_id,
            postal_code=data.get('postal_code', ''),
            phone=data['phone']
        )
        db.session.add(address)
        db.session.flush()  # Get the address_id

        # Create customer
        customer = Customer(
            store_id=data.get('store_id', 1),  # Default to store 1
            first_name=data['first_name'],
            last_name=data['last_name'],
            email=data.get('email'),
            address_id=address.address_id,
            active=True,
            create_date=datetime.utcnow()
        )

        db.session.add(customer)
        db.session.commit()

        # Return created customer
        customer_data = customer.to_dict()

        return jsonify({
            'success': True,
            'message': 'Customer created successfully',
            'data': customer_data
        }), 201

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@customers_bp.route('/<int:customer_id>', methods=['PUT'])
def update_customer(customer_id):
    """
    Helper endpoint: Update customer details
    Args: customer_id - ID of the customer
    Request body: Fields to update
    Returns: Updated customer data
    """
    try:
        customer = Customer.query.get(customer_id)

        if not customer:
            return jsonify({
                'success': False,
                'error': 'Customer not found'
            }), 404

        data = request.get_json()

        # Update customer fields
        if 'first_name' in data and data['first_name']:
            if len(data['first_name']) > 45:
                return jsonify({
                    'success': False,
                    'error': 'First name must be 45 characters or less'
                }), 400
            customer.first_name = data['first_name']

        if 'last_name' in data and data['last_name']:
            if len(data['last_name']) > 45:
                return jsonify({
                    'success': False,
                    'error': 'Last name must be 45 characters or less'
                }), 400
            customer.last_name = data['last_name']

        if 'email' in data:
            if data['email'] and len(data['email']) > 50:
                return jsonify({
                    'success': False,
                    'error': 'Email must be 50 characters or less'
                }), 400
            customer.email = data['email']

        if 'active' in data:
            customer.active = bool(data['active'])

        # Update address if provided
        if customer.address and any(k in data for k in ['address', 'district', 'postal_code', 'phone']):
            if 'address' in data and data['address']:
                customer.address.address = data['address']
            if 'district' in data and data['district']:
                customer.address.district = data['district']
            if 'postal_code' in data:
                customer.address.postal_code = data['postal_code']
            if 'phone' in data and data['phone']:
                customer.address.phone = data['phone']

        db.session.commit()

        customer_data = customer.to_dict()

        return jsonify({
            'success': True,
            'message': 'Customer updated successfully',
            'data': customer_data
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@customers_bp.route('/<int:customer_id>', methods=['DELETE'])
def delete_customer(customer_id):
    """
    Helper endpoint: Delete a customer
    Args: customer_id - ID of the customer
    Returns: Success message
    """
    try:
        customer = Customer.query.get(customer_id)

        if not customer:
            return jsonify({
                'success': False,
                'error': 'Customer not found'
            }), 404

        # Check for active rentals
        active_rentals = customer.rentals.filter_by(return_date=None).count()
        if active_rentals > 0:
            return jsonify({
                'success': False,
                'error': f'Cannot delete customer with {active_rentals} active rental(s). Please return all DVDs first.'
            }), 400

        # Delete customer
        db.session.delete(customer)
        db.session.commit()

        return jsonify({
            'success': True,
            'message': 'Customer deleted successfully'
        }), 200

    except Exception as e:
        db.session.rollback()
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
