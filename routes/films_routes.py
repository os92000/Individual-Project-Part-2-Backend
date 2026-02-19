from flask import Blueprint, jsonify, request
from sqlalchemy import func, or_, desc
from models import db, Film, Actor, Category, Rental, Inventory, film_actor, film_category

films_bp = Blueprint('films', __name__, url_prefix='/api/films')
actors_bp = Blueprint('actors', __name__, url_prefix='/api/actors')


@films_bp.route('/top-rented', methods=['GET'])
def get_top_rented_films():
    """
    Feature 1: Get top 5 rented films of all time
    Returns: List of top 5 most rented films with rental count
    """
    try:
        # Query to get top 5 rented films
        top_films = (
            db.session.query(
                Film,
                func.count(Rental.rental_id).label('rental_count')
            )
            .join(Inventory, Film.film_id == Inventory.film_id)
            .join(Rental, Inventory.inventory_id == Rental.inventory_id)
            .group_by(Film.film_id)
            .order_by(desc('rental_count'))
            .limit(5)
            .all()
        )

        # Convert to response format
        result = []
        for film, rental_count in top_films:
            film_data = film.to_dict()
            film_data['rental_count'] = rental_count
            # Get first category
            categories = film.categories.limit(1).all()
            film_data['category'] = categories[0].name if categories else None
            result.append(film_data)

        return jsonify({
            'success': True,
            'data': result,
            'count': len(result)
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@films_bp.route('/<int:film_id>', methods=['GET'])
def get_film_details(film_id):
    """
    Feature 2 & 4: Get detailed information about a specific film
    Args: film_id - ID of the film
    Returns: Film details including actors, categories, rental info
    """
    try:
        film = Film.query.get(film_id)

        if not film:
            return jsonify({
                'success': False,
                'error': 'Film not found'
            }), 404

        # Get film details
        film_data = film.to_dict(include_details=True)

        # Get rental count
        rental_count = (
            db.session.query(func.count(Rental.rental_id))
            .join(Inventory, Rental.inventory_id == Inventory.inventory_id)
            .filter(Inventory.film_id == film_id)
            .scalar()
        )
        film_data['rental_count'] = rental_count

        # Get available copies
        total_copies = Inventory.query.filter_by(film_id=film_id).count()
        rented_copies = (
            db.session.query(func.count(Inventory.inventory_id))
            .join(Rental, Inventory.inventory_id == Rental.inventory_id)
            .filter(Inventory.film_id == film_id)
            .filter(Rental.return_date.is_(None))
            .scalar()
        )
        film_data['total_copies'] = total_copies
        film_data['available_copies'] = total_copies - (rented_copies or 0)

        return jsonify({
            'success': True,
            'data': film_data
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@films_bp.route('/search', methods=['GET'])
def search_films():
    """
    Feature 3: Search films by name, actor name, or genre
    Query params:
        - q: search query (searches in film title and actor names)
        - genre: category name filter
        - page: page number (default 1)
        - per_page: items per page (default 20)
    Returns: List of films matching search criteria
    """
    try:
        # Get query parameters
        search_query = request.args.get('q', '').strip()
        genre = request.args.get('genre', '').strip()
        page = request.args.get('page', 1, type=int)
        per_page = request.args.get('per_page', 20, type=int)

        # Validate pagination
        if page < 1:
            page = 1
        if per_page < 1 or per_page > 100:
            per_page = 20

        # Build base query
        query = Film.query

        # Apply filters
        if search_query:
            # Search in film title or actor names
            query = query.filter(
                or_(
                    Film.title.ilike(f'%{search_query}%'),
                    Film.film_id.in_(
                        db.session.query(film_actor.c.film_id)
                        .join(Actor, film_actor.c.actor_id == Actor.actor_id)
                        .filter(
                            or_(
                                Actor.first_name.ilike(f'%{search_query}%'),
                                Actor.last_name.ilike(f'%{search_query}%')
                            )
                        )
                    )
                )
            )

        if genre:
            # Filter by genre/category
            query = query.filter(
                Film.film_id.in_(
                    db.session.query(film_category.c.film_id)
                    .join(Category, film_category.c.category_id == Category.category_id)
                    .filter(Category.name.ilike(f'%{genre}%'))
                )
            )

        # Order by title
        query = query.order_by(Film.title)

        # Paginate results
        pagination = query.paginate(page=page, per_page=per_page, error_out=False)

        # Convert to response format
        films = []
        for film in pagination.items:
            film_data = film.to_dict()
            # Get first category
            categories = film.categories.limit(1).all()
            film_data['category'] = categories[0].name if categories else None
            films.append(film_data)

        return jsonify({
            'success': True,
            'data': films,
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


@actors_bp.route('/top', methods=['GET'])
def get_top_actors():
    """
    Feature 3: Get top 5 actors based on number of films in store
    Returns: List of top 5 actors with film count
    """
    try:
        # Query to get top 5 actors by film count
        top_actors = (
            db.session.query(
                Actor,
                func.count(film_actor.c.film_id).label('film_count')
            )
            .join(film_actor, Actor.actor_id == film_actor.c.actor_id)
            .group_by(Actor.actor_id)
            .order_by(desc('film_count'))
            .limit(5)
            .all()
        )

        # Convert to response format
        result = []
        for actor, film_count in top_actors:
            actor_data = actor.to_dict()
            actor_data['film_count'] = film_count
            result.append(actor_data)

        return jsonify({
            'success': True,
            'data': result,
            'count': len(result)
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@actors_bp.route('/<int:actor_id>', methods=['GET'])
def get_actor_details(actor_id):
    """
    Feature 4: Get actor details and their top 5 rented films
    Args: actor_id - ID of the actor
    Returns: Actor details with top 5 most rented films
    """
    try:
        actor = Actor.query.get(actor_id)

        if not actor:
            return jsonify({
                'success': False,
                'error': 'Actor not found'
            }), 404

        # Get actor details
        actor_data = actor.to_dict()

        # Get top 5 rented films for this actor
        top_films = (
            db.session.query(
                Film,
                func.count(Rental.rental_id).label('rental_count')
            )
            .join(film_actor, Film.film_id == film_actor.c.film_id)
            .join(Inventory, Film.film_id == Inventory.film_id)
            .join(Rental, Inventory.inventory_id == Rental.inventory_id)
            .filter(film_actor.c.actor_id == actor_id)
            .group_by(Film.film_id)
            .order_by(desc('rental_count'))
            .limit(5)
            .all()
        )

        # Convert films to response format
        films = []
        for film, rental_count in top_films:
            film_data = film.to_dict()
            film_data['rental_count'] = rental_count
            films.append(film_data)

        actor_data['top_rented_films'] = films
        actor_data['total_films'] = actor.films.count()

        return jsonify({
            'success': True,
            'data': actor_data
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500


@films_bp.route('/categories', methods=['GET'])
def get_categories():
    """
    Helper endpoint: Get all film categories
    Returns: List of all categories
    """
    try:
        categories = Category.query.order_by(Category.name).all()

        result = [category.to_dict() for category in categories]

        return jsonify({
            'success': True,
            'data': result,
            'count': len(result)
        }), 200

    except Exception as e:
        return jsonify({
            'success': False,
            'error': str(e)
        }), 500
